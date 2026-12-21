CoachDevOps AI Lab 02 — dynamic Jenkins jobs
Use the files in this ZIP with the updated article.
1. Back up your existing project. Replace app.py, agent.py, jenkins_tools.py,
   and .streamlit/config.toml. Existing .env is NOT included in this archive.
2. Delete the JENKINS_JOB line in your private .env. Keep your actual API keys,
   Jenkins URL, username, and API token. For a new project copy .env.example.
3. Start your existing secure SSH tunnel if using remote HTTP Jenkins.
4. Activate the virtual environment, install requirements if necessary:
   python -m pip install -r requirements.txt
5. Restart: python -m streamlit run app.py
6. Select a readable lab job, analyze it, and verify against Jenkins.
Only lab jobs with non-sensitive logs should be used. Do not commit .env.
The job list includes top-level jobs and up to three nested folder levels.
