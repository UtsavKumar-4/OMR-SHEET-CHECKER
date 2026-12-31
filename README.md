# OMR Sheet Checker

Python and OpenCV application for reading filled Optical Mark Recognition (OMR)
sheets, extracting marked answers, evaluating them against answer keys, and
exporting CSV results.

## Start the web dashboard

Windows: Install Python 3.11 or 3.12, extract the entire project ZIP, then
double-click **Start Dashboard.bat**. The first launch downloads dependencies
into a dedicated virtual environment. Keep the terminal open during use.
On any platform, you can instead use these commands in a new virtual environment:

```sh
python -m pip install -r requirements.web.txt
python dashboard.py
```

Visit **http://127.0.0.1:5050** and click **Try a sample** to process a real
five-question scan without saving a record. Stop the server with Ctrl+C.

1. Select 50 or 100 questions and download the matching blank form and CSV.
   Print the full form. Use a dark pen and keep the four squares and top bar visible.
   For the 5 and 11 question demo layouts, follow the sample scan instead.
2. Fill every CSV row with one answer, for example `q1,A` then `q2,D`.
   Save as UTF-8 CSV. Use A–D (A–E for the 5-question sample).
3. Enter the student name, unique roll number and exam. Upload one upright
   JPG, PNG or single-page PDF and the key (16 MB combined, 20 MP per image).
4. Calculate and check detections before saving. Each exact match earns 1.
   Blank, multiple and wrong answers earn 0. These rules apply to the dashboard.
   Use the CLI below for custom templates or weighted marking schemes.
5. Search Student history by roll, name or exam. Excel and PDF reports include
   the reviewed answers, key, and verdicts. Use Latin text for PDF names.

The dashboard is for one trusted local user. It has no sign-in or public hosting.
Results and keys are stored in `instance/results.sqlite3`, excluded from Git.
Keep that file private and back it up before moving the project. Uploaded scans
are not retained. The average is the mean of attempt percentages.

## Command-line features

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

This project is based on
[OMRChecker](https://github.com/Udayraj123/OMRChecker), originally created by
Udayraj Deshmukh and other contributors. It is distributed under the
[MIT License](LICENSE). See [Contributors.md](Contributors.md) for contributors.

The original project also acknowledges Adrian Rosebrock (PyImageSearch),
Harrison Kinsley (sentdex), Satya Mallic (LearnOpenCV), and the Technothlon
student organization at IIT Guwahati.
