import json
import logging
import os
import shutil
import subprocess
from glob import escape
from io import BytesIO
from itertools import chain
from pathlib import Path
from typing import TYPE_CHECKING, Any, Callable, Literal

from pytest_nodeid_to_filepath import get_filepath
from pytest_nodeid_to_filepath.main import FILEPATHS  # HACK

if TYPE_CHECKING:
    # Always true for type checker. Always false during runtime.
    from PIL import Image
    from plotly.graph_objects import Figure

try:
    from PIL import Image

    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False


try:
    from plotly.graph_objects import Figure

    PLOTLY_AVAILABLE = True
except ImportError:
    PLOTLY_AVAILABLE = False

from pytest_approval.compare import (
    compare_files,
    compare_image_contents_only,
    compare_text,
)
from pytest_approval.definitions import (
    BASE_DIR,
    BINARY_EXTENSIONS,
    REPORTERS,
)
from pytest_approval.utils import sort_dict

logger = logging.getLogger(__name__)

# will be instantiated during pytest configuration by plugin.py
ROOT_DIR: str = ""
APPROVALS_DIR: str = ""
AUTO_APPROVE: bool = False


class NoApproverFoundError(FileNotFoundError):
    def __init__(self):
        super().__init__("No working approver could be found.")


def verify(
    data: str,
    *,
    extension: str = ".txt",
    report_always: bool = False,
    scrub: Callable[[str], str] | tuple[Callable[[str], str], ...] | None = None,
) -> bool:
    """Verify.

    Args:
        report_always: Always report even if received and approved are equal.
    """
    return _verify(
        data,
        extension,
        report_always=report_always,
        compare=compare_text,
        scrub=scrub,
    )


def verify_binary(
    data: bytes,
    *,
    extension: str,  # TODO use extensions from BINARY_EXTENSIONS
    report_always: bool = False,
) -> bool:
    return _verify(
        data,
        extension,
        binary=True,
        report_always=report_always,
        compare=compare_files,
    )


def verify_image(
    data: bytes,
    *,
    extension: Literal[".jpg", ".jpeg", ".png"],
    report_always: bool = False,
    content_only: bool = False,
) -> bool:
    """Verify image.

    Args:
        content_only: only compare content without metadata.
    """
    if content_only:
        return _verify(
            data,
            extension,
            binary=True,
            image=True,
            report_always=report_always,
            compare=compare_image_contents_only,
        )
    return _verify(
        data,
        extension,
        binary=True,
        image=True,
        report_always=report_always,
        compare=compare_files,
    )


def verify_pdf(
    data: bytes,
    *,
    extension: Literal[".pdf"],
    report_always: bool = False,
) -> bool:
    """Verify pdf."""
    return _verify(
        data,
        extension,
        binary=True,
        pdf=True,
        report_always=report_always,
        compare=compare_files,
    )


if PIL_AVAILABLE:

    def _pillow_image_to_bytes(image: Image.Image, extension: str) -> bytes:
        buffer = BytesIO()
        format_ = extension.replace(".", "")
        if format_ == "jpg":
            format_ = "jpeg"
        image.save(buffer, format=format_)
        return buffer.getvalue()

    def verify_image_pillow(
        data: Image.Image,
        *,
        extension: Literal[".jpg", ".jpeg", ".png"],
        report_always: bool = False,
        content_only: bool = False,
    ) -> bool:
        """Verify pillow image.

        Args:
            content_only: only compare content without metadata.
        """
        raw = _pillow_image_to_bytes(data, extension)
        return verify_image(
            raw,
            extension=extension,
            report_always=report_always,
            content_only=content_only,
        )


if PLOTLY_AVAILABLE:

    def verify_plotly(
        data: str | dict | Figure,
        *,
        # TODO: Maybe support all plotly to_image formats?
        extension: Literal[".json"] = ".json",
        report_always: bool = False,
        remove_image: bool = False,
    ) -> bool:
        """Verify Plotly figure. Compare as JSON but report as image (PNG).

        Depends on https://plotly.com/python/static-image-export/#install-dependencies

        Args:
            report_always: Always report even if received and approved are equal.
                The approved image does not exist. Only the received image is reported.
                To pass the verification approval needs to be given again.
            remove_image: Wether to remove or keep the image after reporting.
        """
        if isinstance(data, dict):
            data = Figure(data)
        elif isinstance(data, str):
            data = Figure(json.loads(data))

        data_json = data.to_json()

        # First verify JSON without reporting (Compare JSON)
        success = _verify(data_json, extension=extension, report_suppress=True)
        if (success and not report_always) or is_continuous_environment():
            return success

        # Second verify Image with reporting (Report image) if JSON is different
        figure = Figure(json.loads(data_json))
        data_image = figure.to_image(format="png")
        success = verify_image(
            data_image,
            extension=".png",
            report_always=report_always,
        )

        # Remove images
        if remove_image:
            path = get_filepath(count=False, directory=APPROVALS_DIR)
            filename = path.name
            directory = path.parent
            [file.unlink() for file in directory.glob(escape(filename) + "*.png")]

        # Create approved file with Plotly JSON
        if success:
            # HACK: Remove paths generated in previous call to verify w/ JSON
            FILEPATHS.pop(-3)  # approved.json
            FILEPATHS.pop(-3)  # received.json
            _verify(
                data_json,
                extension=extension,
                report_suppress=True,
                auto_approve=True,
            )
            return True
        else:
            return False


def verify_json(
    data: str | dict | list | Any,
    *,
    extension: Literal[".json"] = ".json",
    report_always: bool = False,
    sort: bool = False,
    scrub: Callable[[str], str] | tuple[Callable[[str], str], ...] | None = None,
) -> bool:
    """Verify as JSON.

    Accepts data as JSON string or JSON serializable object.
    """
    if isinstance(data, str):
        data = json.loads(data)
    if sort and isinstance(data, dict):
        data = sort_dict(data)
    elif sort and isinstance(data, list):
        data.sort()
    data = json.dumps(data, indent=True)
    return _verify(
        data,
        extension=extension,
        report_always=report_always,
        compare=compare_text,
        scrub=scrub,
    )


def _verify(
    data: Any,
    extension: str,
    *,
    binary: bool = False,
    image: bool = False,
    pdf: bool = False,
    report_always: bool = False,
    report_suppress: bool = False,
    auto_approve: bool = False,
    compare: Callable = compare_text,
    scrub: Callable[[str], str] | tuple[Callable[[str], str], ...] | None = None,
) -> bool:
    received = get_filepath(extension=".received" + extension, directory=APPROVALS_DIR)
    approved = get_filepath(extension=".approved" + extension, directory=APPROVALS_DIR)
    _write(data, received, approved, binary, scrub)

    if AUTO_APPROVE or auto_approve:
        shutil.copyfile(received, approved)

    comparison = compare(received, approved)
    if comparison and not report_always:
        received.unlink()
        return True
    else:
        if not report_suppress:
            _report(received, approved, binary, image, pdf)
        if compare(received, approved):
            received.unlink()
            return True
        else:
            # Clean-up empty files
            if os.stat(approved).st_size == 0:
                approved.unlink()
            elif image or pdf:
                empty = Path(BASE_DIR / "empty_files" / "empty").with_suffix(
                    approved.suffix
                )
                if compare(empty, approved):
                    approved.unlink()

            return False


def _write(
    data,
    received: Path,
    approved: Path,
    binary: bool,
    scrub: Callable[[str], str] | tuple[Callable[[str], str], ...] | None = None,
):
    """Write received to disk and create empty approved file if not exists."""
    received.parent.mkdir(exist_ok=True, parents=True)
    approved.parent.mkdir(exist_ok=True, parents=True)
    if binary:
        _write_binary(data, received, approved)
    else:
        _write_text(data, received, approved, scrub)


def _write_binary(data, received: Path, approved: Path):
    with open(received, "wb") as file:
        file.write(data)
    if not approved.exists():
        empty_file = Path(BASE_DIR / "empty_files" / "empty").with_suffix(
            approved.suffix
        )
        try:
            shutil.copy(empty_file, approved)
        except FileNotFoundError as e:
            raise ValueError(
                "Extension '{0}' not supported. ".format(approved.suffix)
                + "Extension for binary verification must be one of: {0}".format(
                    BINARY_EXTENSIONS
                )
            ) from e


def _write_text(
    data,
    received: Path,
    approved: Path,
    scrub: Callable[[str], str] | tuple[Callable[[str], str], ...] | None = None,
):
    if len(data) == 0 or data[-1] != "\n":
        data = data + "\n"
    if scrub is not None:
        if isinstance(scrub, tuple):
            for s in scrub:
                data = s(data)
        else:
            data = scrub(data)
    received.write_text(data)
    if not approved.exists():
        approved.touch()


def _report(received: Path, approved: Path, binary: bool, image: bool, pdf: bool):
    if is_continuous_environment():
        reporters = {"diff": REPORTERS["diff"]}
    elif image:
        reporters = {k: v for k, v in REPORTERS.items() if v["image"]}
    elif pdf:
        reporters = {k: v for k, v in REPORTERS.items() if v["pdf"]}
    elif binary:
        reporters = {k: v for k, v in REPORTERS.items() if v["binary"]}
    else:
        reporters = REPORTERS
    commands = [r["commands"] for r in reporters.values()]
    for command in list(chain.from_iterable(commands)):
        command = [c.replace("%received", str(received)) for c in command]
        command = [c.replace("%approved", str(approved)) for c in command]
        try:
            completed_process = subprocess.run(  # noqa S603
                command,
                capture_output=True,
                check=False,
            )
            if completed_process.returncode == 127:  # command not found
                raise FileNotFoundError()  # noqa: TRY301
        except FileNotFoundError:
            logger.debug(f"Failed to run command `{' '.join(command)}` as approver.")
            continue
        if completed_process.returncode == 0:
            return
        elif completed_process.returncode == 1:
            msg = (
                "Received is different from approved:\n"
                + f"\t{received}\n\t{approved}\n"
            )
            print(msg, completed_process.stdout.decode("utf-8"), sep="\n")
            return False
        else:
            raise NoApproverFoundError()


def is_continuous_environment() -> bool:
    return os.environ.get("CI") is not None
