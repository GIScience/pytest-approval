# CHANGELOG

## 0.19.0

* upgrade dependencies

## 0.18.1

* tests: re-approve plotly report always in CI test (8fad617)
* ci/jenkins: set CI environment variable to conditionally skip tests (fb2be34)

## 0.18.0

* plotly: keep approved PNG. Optionally remove after reporting. (8e73599)
* dependencies: bump uv build tools from below 0.12 to below 0.13 (89d2dce)
* dependencies: run uv sync --all-groups --upgrade (5b55626)
* verify-binary: support parquet files (8eef7e6)
* empty-files: remove empty files which are not supported yet (427f459)
* docs: make usage examples more concise (25ec110)

## 0.17.0

* build: change source of `pytest_nodeid_to_filepath` to pypi (4de2498)

## 0.16.2

* build: update dependencies by running `uv sync --all-extras --upgrade` (17c3aa2)

## 0.16.1

* fix: do not write approval dir into pytest-nodeid-to-filepath module (f90c8d0)

## 0.16.0

* fix(verify-plotly): properly clean-up images and get naming right (0ddb6ca)
    * Fix glob pattern to clean-up temporary images.
    * Fix filepath generation for multiple calls to verify_json during verify_plotly.
* build: upgrade Pytest to version 9 (23b139b)
* factor out naming logic to [pytest-nodeid-to-filepath](https://github.com/GIScience/pytest-nodeid-to-filepath) library (f109cf2)
    * pytest-nodeid-to-filepath tries to use keep param from the Pytest node
      ID if possible and falls back to hash if not.
* build: bump uv_build to < 0.12 (1de142f)
* chore: reformat pyproject.toml and remove deprecated license classifier (7031033)
* build: upgrade ruff (0d1a4ac)

## 0.15.1

* feat: support pycharm via snap (5e4727a)
* fix(verify-plotly): remove all temporary png files (b0be441)

## 0.14.0

* fix: use new commands to open PyCharm on macOS and via Flatpak (3d2ba87)
* refactor: make list of reporters a dict and add binary flag (9dfc351) 

## 0.13.0

- build/tests: add pytest-randomly to run tests in random order (#2296c6f)
* build(ci)/tests: add pytest-xdist and run tests in CI in parallel (5d663a5)
* fix: separately try to import verify_plotly and verify_image_pillow (57858a1)

## 0.12.0

- fix: add pycharm and code programs paths for macOS to BINARY_REPORER (#c2ae2be)
- build: run uv sync --upgrade (#f08e0ab)
- docs: various improvements to the documentation
- build(ci): run pytest-markdown-docs in CI (#8544303)

## 0.11.0

- fix: use last `]` of pytest node ID for computing hash naming  (#999a298)
    - previously naming of parametrized tests produced unexpected name if parameter
      contained multiple closing brackets (`]`)
- refactor: add auto-approve as argument to private _verify function and add
  path with directories to NAMES_WITHOUT_EXTENSION list (#097763b)
- fix: remove approval file if reporting failed and file is empty (#9727e66)
- refactor: do not raise assertion error if gnu diff is reporter (#839f370)
- feat: verify ploty figure (#2076c69, #3b19d68)

## 0.9.0

- feat: use gnu diff tool as reporter if CI is detected via env (#fa622be)

## 0.8.0

- feat(datetime-scrubber): support milliseconds format between 1 and 6 places (#5d343bbcc1111cf46b0f06b5949eda036531cea9)

## 0.7.0

- feat: make usage of multiple scrubbers possible (#5136457)

## 0.6.0

- feat: add uuid scrubber (#d86f1f1ca37e15e99df62006e464ba0e3feab3c5)

## 0.5.0

- feat: add more formats to date-time scrubber (#b03be9e)

## 0.4.0

- feat: optional scrub text input by providing a scrubber function. A datetime scrubber is provided. (#10d6ca5)

## 0.3.0

- fix: move utility function depended on pillow to conditional block (#965920f)

## 0.2.0

* fix: create parent directories of file names if not exists (#6a37909)
