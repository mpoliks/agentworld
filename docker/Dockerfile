# A small Linux for the worlds in which agents write programs. Use it through scripts/in_docker.sh.
# The same Python as the sandbox of 200 ran on. It includes git, and exists for Intel and for Apple chips.
FROM python:3.13.18-trixie

# The closed box starts /usr/bin/python3 (scripts/swarm/native/problems.py). Debian has another version there.
RUN ln -sf /usr/local/bin/python3 /usr/bin/python3 \
 && pip install --no-cache-dir --root-user-action=ignore numpy==2.5.5 scipy==1.18.1 pytest==9.0.3 \
 && git config --system --add safe.directory '*'

# The box covers up /home, so the agents' programs see nothing of the repository.
WORKDIR /home/agentworld
ENV PYTHONPATH=/home/agentworld PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
