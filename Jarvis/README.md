# J.A.R.V.I.S.

J.A.R.V.I.S. is a standalone Python AI assistant. It runs as a conversational
terminal chat by default and can optionally use a microphone and text-to-speech.
It can search the web, open websites, check basic system status, and manage local
notes and tasks.

## Setup

Requires Python 3.10 or newer and an OpenAI API key.

```sh
cd Jarvis
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Set the API key either in the shell or in a `Jarvis/.env` file:

```sh
export OPENAI_API_KEY="your-api-key"
```

The `.env` file is loaded from this directory, regardless of the current
working directory. Optionally set `OPENAI_MODEL` to change the default model.

## Run

Start the standalone terminal chat:

```sh
python JARVIS.py
```

Type `exit`, `quit`, or `goodbye` to end the chat. The assistant retains
conversation context for the current run. Notes and tasks are stored locally
beside the script in `jarvis_notes.txt` and `jarvis_tasks.json`.

To select a model for one run:

```sh
python JARVIS.py --model gpt-4o-mini
```

Run the local checks with:

```sh
python -m unittest discover -s . -p 'test_*.py' -v
```

## Optional voice mode

Install the extra voice dependencies and start with `--voice`:

```sh
python -m pip install -r requirements-voice.txt
python JARVIS.py --voice
```

On macOS, microphone access may need to be enabled for the terminal app. If
PyAudio cannot be installed, install PortAudio first with `brew install
portaudio`, then retry the requirements installation. Voice recognition uses
the Google Speech Recognition service and therefore requires internet access.
