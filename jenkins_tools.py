import os
from dataclasses import dataclass, field
from urllib.parse import quote, urlsplit

import requests
from dotenv import load_dotenv
from agents import RunContextWrapper, function_tool

load_dotenv()

@dataclass
class Investigation:
    job: str
    build: dict = field(default_factory=dict)
    logs: str = ""
    activity: list = field(default_factory=list)
    errors: list = field(default_factory=list)


def get(path, params=None):
    base = os.environ["JENKINS_URL"].rstrip("/")
    parsed = urlsplit(base)
    local_http = parsed.scheme == "http" and parsed.hostname in (
        "localhost", "127.0.0.1", "::1"
    )
    if parsed.scheme != "https" and not local_http:
        raise ValueError("Use HTTPS or an SSH tunnel for remote Jenkins.")
    if not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError("Invalid Jenkins URL.")
    try:
        r = requests.get(
            f"{base}/{path}", params=params,
            auth=(os.environ["JENKINS_USER"], os.environ["JENKINS_API_TOKEN"]),
            timeout=15, allow_redirects=False
        )
    except requests.exceptions.SSLError:
        raise RuntimeError("TLS verification failed. Check the HTTPS certificate.") from None
    except requests.exceptions.Timeout:
        raise RuntimeError("Jenkins timed out. Check network connectivity.") from None
    except requests.exceptions.RequestException:
        raise RuntimeError("Cannot reach Jenkins. Check URL and SSH tunnel.") from None

    fixes = {401: "Check Jenkins username and API token.",
             403: "Check Jenkins read permissions.",
             404: "Check job name and whether a build exists."}
    if r.status_code != 200:
        raise RuntimeError(f"Jenkins HTTP {r.status_code}: " +
                           fixes.get(r.status_code, "Verify the Jenkins endpoint."))
    return r


def list_jobs():
    """Discover readable jobs, including up to three nested folder levels."""
    tree = "name,color"
    for _ in range(3):
        tree = f"name,color,jobs[{tree}]"
    data = get("api/json", {"tree": f"jobs[{tree}]"}).json()
    if not isinstance(data, dict) or not isinstance(data.get("jobs"), list):
        raise ValueError("Unexpected Jenkins job list response.")

    def collect(items, prefix=""):
        jobs = []
        for item in items:
            name = item.get("name")
            if not isinstance(name, str) or not name or name in (".", "..") or "/" in name:
                continue
            full_name = f"{prefix}/{name}" if prefix else name
            if isinstance(item.get("jobs"), list):
                jobs.extend(collect(item["jobs"], full_name))
            elif isinstance(item.get("color"), str):
                jobs.append(full_name)
        return jobs

    return sorted(set(collect(data["jobs"])), key=str.casefold)


def get_job(job, path, params=None):
    """Build a job-relative path within the configured Jenkins server."""
    parts = job.split("/")
    if any(not p or p in (".", "..") for p in parts):
        raise ValueError("Invalid Jenkins job name.")
    encoded = "/job/".join(quote(p, safe="") for p in parts)
    return get(f"job/{encoded}/{path}", params)


@function_tool
def get_build_status(ctx: RunContextWrapper[Investigation]) -> str:
    """Retrieve the latest build status of the user-selected Jenkins job."""
    if ctx.context.build:
        return str(ctx.context.build)
    try:
        data = get_job(ctx.context.job, "lastBuild/api/json", {
            "tree": "number,result,building"
        }).json()
        if not isinstance(data, dict) or not isinstance(data.get("number"), int):
            raise ValueError("Unexpected Jenkins response.")
        ctx.context.build = data
        ctx.context.activity.append("get_build_status")
        return str(data)
    except (ValueError, RuntimeError, KeyError) as exc:
        message = str(exc) if isinstance(exc, RuntimeError) else "Invalid Jenkins configuration or build response."
        ctx.context.errors.append(message)
        return "ERROR: " + message


@function_tool
def get_console_logs(ctx: RunContextWrapper[Investigation], build_number: int) -> str:
    """Retrieve console log tail for the selected job and identified build."""
    if build_number < 1 or build_number != ctx.context.build.get("number"):
        return "ERROR: Get the latest build status first and use its exact number."
    try:
        ctx.context.logs = get_job(
            ctx.context.job, f"{build_number}/consoleText"
        ).text[-12000:]
        ctx.context.activity.append("get_console_logs")
        return ctx.context.logs
    except (ValueError, RuntimeError, KeyError) as exc:
        message = str(exc) if isinstance(exc, RuntimeError) else "Invalid Jenkins configuration."
        ctx.context.errors.append(message)
        return "ERROR: " + message
