# OMR Sheet Checker

Python and OpenCV application for reading filled Optical Mark Recognition (OMR)
sheets, extracting marked answers, evaluating them against answer keys, and
exporting CSV results.

## Features

- Process scanned sheets, mobile photos and supported PDF inputs.
- Define custom bubble layouts using JSON templates.
- Configure preprocessing, alignment and image quality settings.
- Evaluate responses with answer keys and configurable marking schemes.
- Export responses, scores and annotated images.

## Installation

Install Python 3.11 (recommended) and Git. In a terminal, run:

```bash
git clone https://github.com/UtsavKumar-4/OMR-SHEET-CHECKER.git
cd OMR-SHEET-CHECKER
python -m venv .venv
```

Activate the environment:

- Windows PowerShell: `.\.venv\Scripts\Activate.ps1`
- Linux/macOS: `source .venv/bin/activate`

Install dependencies, including OpenCV:

```bash
python -m pip install -r requirements.txt opencv-python
```

## Run

Try an included sample:

```bash
python main.py --inputDir samples/sample1
```

For your own sheets, put the images and a matching `template.json` into
`inputs/`. Add `config.json` or `evaluation.json` if needed.

```bash
python main.py --inputDir inputs --outputDir outputs
```

Use `python main.py --help` to list command-line options. The `--setLayout`
option helps configure the template visually and requires a desktop display.

Results are saved in the output directory. CSV files can be opened in Excel or
another spreadsheet application.

## Samples and configuration

- `samples/sample1` through `samples/sample6`: different layouts and scanning
  scenarios, including PDF inputs and alignment.
- `samples/answer-key/`: CSV answer keys and weighted answers.
- `samples/community/`: additional layouts covered by the automated tests.

Configure PDF rendering with `pdf_params` in `config.json` (see
`samples/sample2/config.json`). Additional examples and detailed configuration
instructions are available in the [upstream user guide](https://github.com/Udayraj123/OMRChecker/wiki/User-Guide).
Optional community layouts by DomBrzezinski, EricSoOSU, dxuian and samuelIkoli
are available in the original project's samples and in this repository's
history.

## Development and tests

In an activated development environment:

```bash
python -m pip install -r requirements.dev.txt
python -m pytest
```

The test suite includes sample processing, template validation, and edge cases.
For desktop visualization use the regular OpenCV package; the CI workflow uses
the headless package for automated tests.

## License and credits

This project is a fork of
[OMRChecker](https://github.com/Udayraj123/OMRChecker), originally created by
Udayraj Deshmukh and other contributors. It is distributed under the
[MIT License](LICENSE). See [Contributors.md](Contributors.md) for contributors.

The original project also acknowledges Adrian Rosebrock (PyImageSearch),
Harrison Kinsley (sentdex), Satya Mallic (LearnOpenCV), and the Technothlon
student organization at IIT Guwahati.
