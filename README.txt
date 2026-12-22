# CoachDevOps AI Lab 02 — Jenkins Troubleshooting Agent

Build a read-only AI agent that connects to a real Jenkins server, retrieves build status and console logs, and recommends evidence-based fixes.

**By Coach AK (Ananth Kannan) · CoachDevOps AI Learning Series**

[Step-by-step tutorial](https://www.coachdevops.com/2026/12/build-first-ai-agent-devops-jenkins.html) · [AI Lab 01 — Personal AI Assistant](https://www.coachdevops.com/2026/12/build-first-personal-ai-assistant.html) · [CoachDevOps](https://www.coachdevops.com/)

## What you will build

A locally hosted Streamlit dashboard that lets you:

- Discover readable Jenkins jobs dynamically, including jobs within up to three nested folder levels.
- Select a job and ask a troubleshooting question.
- Retrieve the latest build number, status and console log tail.
- See successful tool calls and a troubleshooting report with evidence and suggested validation.
- Manually fix the pipeline in Jenkins and analyze the next build to verify recovery.

Unlike standard chat without a Jenkins integration, this agent can retrieve build evidence directly rather than requiring you to copy and paste logs.

**The agent is read-only. It does not trigger builds, edit pipelines, or deploy changes.**

## Architecture

```mermaid
flowchart TD
    A[DevOps engineer] --> B[Streamlit dashboard: app.py]
    B --> C[Agents SDK Runner]
    C <--> D[OpenAI model]
    C --> E[Python tools: jenkins_tools.py]
    E --> F[Get latest build status]
    E --> G[Get console logs for identified build]
    F --> H[Jenkins REST API]
    G --> H
    H --> F
    H --> G
    E --> C
    C --> I[Troubleshooting report and verified build metrics]
    I --> B
```

The model requests tools, Python executes the Jenkins API calls, and the Agents SDK coordinates the investigation. The selected job is held in local application context. The engineer reviews recommendations before making changes.

## Prerequisites

- Python 3.11 or newer (3.12 recommended for the lab), Git and a terminal.
- A running Jenkins instance with a disposable Pipeline job.
- A Jenkins lab account with read-only access and an API token.
- An OpenAI API key with API billing enabled and access to the configured model. ChatGPT subscriptions do not include API credits.
- A local Jenkins connection, an SSH tunnel, or a trusted HTTPS endpoint.

## 1. Clone and install

### macOS / Linux

```bash
git clone https://github.com/akannan1087/jenkins-ai-agent.git
cd jenkins-ai-agent
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env
```

### Windows PowerShell

```powershell
git clone https://github.com/akannan1087/jenkins-ai-agent.git
cd jenkins-ai-agent
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

If PowerShell blocks script activation, use the virtual environment's Python directly or follow your organization's execution policy. Do not bypass an organizational security policy.

## 2. Prepare a Jenkins lab job

1. In Jenkins, create a Pipeline job named `ai-demo` using an account authorized to configure and run lab jobs.
2. Choose **Pipeline script**, copy the contents of [Jenkinsfile](Jenkinsfile) into the script field and save.
3. Select **Build Now**. The supplied pipeline intentionally fails in the Unit Test stage; it does not perform a real HTTP test.
4. Create a separate read-only account with Overall/Read and Job/Read for the disposable lab jobs and necessary folders, using the configured Jenkins authorization strategy. Do not grant build, configure or administrator permissions.
5. Sign in as that account, generate an API token under your user security settings, and keep it private.

See the [full tutorial](https://www.coachdevops.com/2026/12/build-first-ai-agent-devops-jenkins.html) for setup details.

## 3. Configure the connection

Edit your private `.env` file with your own values:

```dotenv
OPENAI_API_KEY=your-openai-api-key
OPENAI_MODEL=gpt-4.1-mini
JENKINS_URL=http://127.0.0.1:8080
JENKINS_USER=readonly-user
JENKINS_API_TOKEN=your-jenkins-token
```

Do not put real credentials in `.env.example`, screenshots, video recordings or Git commits.

### Jenkins on AWS EC2 or another remote HTTP server

For a remote Jenkins instance reachable by SSH, establish a local tunnel in a separate terminal and keep it open:

```bash
ssh -i /path/to/your-key.pem -N -o ExitOnForwardFailure=yes \
  -L 127.0.0.1:8080:127.0.0.1:8080 ubuntu@YOUR_EC2_PUBLIC_DNS
```

Adjust the SSH username and key path to your server. Restrict SSH access to authorized sources. Do not expose Jenkins port 8080 publicly for this lab. Set `JENKINS_URL=http://127.0.0.1:8080`. If the local port is busy, forward another local port and update the URL accordingly.

If your Jenkins server already has a valid HTTPS endpoint, use that URL instead. The app rejects remote unencrypted HTTP.

Verify the lab job API before launching:

```bash
curl -i -u readonly-user "http://127.0.0.1:8080/job/ai-demo/lastBuild/api/json?tree=number,result,building"
```

Enter your Jenkins API token when prompted for the password. Use `curl.exe` in PowerShell. Replace the username, URL and job as needed. Expect HTTP 200 and a JSON build record.

## 4. Launch the dashboard

```bash
python -m streamlit run app.py
```

Open [http://127.0.0.1:8501](http://127.0.0.1:8501).

The dashboard includes a connection/job-count indicator, Refresh Jenkins jobs button, job selector, question field and Analyze build button.

1. Select `ai-demo` from the dropdown.
2. Ask: **Why did my latest build fail?**
3. Select **Analyze build**.
4. Compare the build number, result, tool activity and report with Jenkins.
5. Expand the retrieved console log tail to verify the evidence locally.

The agent is instructed to organize its report under:

- **Build summary**
- **Evidence**
- **Likely cause**
- **Recommended fix**
- **Validation**

Report text varies between runs. Confirm both successful tool calls and verify recommendations against the actual Jenkins logs.

## 5. Demonstrate recovery

Using your authorized Jenkins account, replace the intentionally failing step in the lab pipeline with:

```groovy
steps { echo 'Lab test passed' }
```

Save the pipeline and trigger another build manually. Once it completes, analyze the same job again with the question:

> Did my latest build succeed? What evidence confirms recovery?

Verify that the build number increased and the result is SUCCESS. The replacement is only for this synthetic lab; in a real project, fix the underlying application or test instead of bypassing a failing test.

## Project structure

```text
jenkins-ai-agent/
├── app.py                    # Streamlit UI and agent execution
├── agent.py                  # Model, instructions and registered tools
├── jenkins_tools.py          # Jenkins API, job discovery and tool context
├── Jenkinsfile               # Deliberately failing demo pipeline
├── requirements.txt          # Python dependencies
├── .env.example              # Configuration template (no real keys)
├── .gitignore                # Exclude local credentials and caches
└── .streamlit/
    └── config.toml            # Local-only server and CoachDevOps theme
```

The app reads your private `.env` file (not included in the repository). The agent has two registered tools: `get_build_status` and `get_console_logs`. Job discovery is performed by the application, not by a model-driven tool.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| Jenkins HTTP 401 | Verify username and token. |
| Jenkins HTTP 403 | Verify Overall/Read, Job/Read and folder permissions. |
| Jenkins HTTP 404 | Confirm job URL and that a build exists. |
| No jobs in dropdown | Confirm readable lab jobs and select Refresh Jenkins jobs. |
| Connection refused or timeout | Check Jenkins, SSH tunnel and URL. |
| TLS error | Use a valid HTTPS certificate or a secure SSH tunnel. |
| Missing Python package | Activate your virtual environment and install requirements. |
| OpenAI API error | Verify API key, API billing, model access and connectivity. |
| Streamlit port busy | Run `python -m streamlit run app.py --server.port 8502`. |
| Missing evidence | Compare the report with the full Jenkins logs locally. |

## Security and scope

- Restrict the Jenkins account to disposable, non-sensitive lab jobs. The dropdown lists jobs readable by that account; it is not a separate access-control boundary.
- Jenkins log text is sent to the OpenAI model. The 12,000-character log-tail limit and disabled SDK tracing are not secret redaction. Never analyze production logs, credentials, private source code or customer data with this example.
- Verify both tool activity and the report before acting. AI recommendations can be incorrect.
- Keep the Streamlit application bound to localhost; do not expose it as a public service.
- API usage may incur charges. Stop Streamlit and the SSH tunnel when finished, revoke the lab token and remove disposable jobs if no longer needed.

This is an educational lab, not a production-ready incident remediation system. Dependency versions are not fully pinned; test the environment before recording or teaching.

## Learn more

- [Full CoachDevOps AI Lab 02 tutorial](https://www.coachdevops.com/2026/12/build-first-ai-agent-devops-jenkins.html)
- [OpenAI Agents SDK](https://openai.github.io/openai-agents-python/)
- [Jenkins Remote Access API](https://www.jenkins.io/doc/book/using/remote-access-api/)
- [Streamlit documentation](https://docs.streamlit.io/)
- [CoachDevOps hands-on tutorials](https://www.coachdevops.com/p/devops-tutorials.html)

---

**CoachDevOps — Learn. Build. Transform.**
