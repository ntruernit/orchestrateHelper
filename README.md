# orchestrateHelper

CLI helper for IBM watsonx Orchestrate — export and import agents across environments.

> This helper was built because the WXO UI currently does not support agent export/import to local file. For any questions, reach out to [nils.truernit(at)ibm.com](mailto:nils.truernit@ibm.com).

## Requirements

Python 3.11

## Setup

```bash
git clone <repo-url>
cd orchestrateHelper
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Activate your Orchestrate environment:

```bash
orchestrate env add --name HELPER --url <your-service-url>
orchestrate env activate HELPER --api-key <your-api-key>
```

- **Service URL** — found by clicking your Orchestrate instance in the [IBM Cloud resource list](https://cloud.ibm.com/resources)
- **API key** — create one at [https://cloud.ibm.com/iam/apikeys](https://cloud.ibm.com/iam/apikeys)

## Usage

Run without arguments for interactive mode:

```bash
python main.py
```

You'll be prompted to choose between exporting or importing an agent. Exports are saved to the `exports/` directory.

### Commands

```bash
# List agents
python main.py list-agents

# Export an agent (saved to exports/<name>.zip)
python main.py export-agent --name <agent-name>

# Import an agent from a zip
python main.py import-agent
python main.py import-agent --file exports/<name>.zip
```
