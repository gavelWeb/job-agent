# Job Agent — Ansible automation

Ansible provisioning for the existing Debian Job Agent development host.

## Design decisions

- Ansible configures the host and application prerequisites.
- The existing Bash launcher remains responsible for runtime startup.
- Puppet is intentionally not installed or configured.
- No Docker, Kubernetes, or new systemd application services are introduced.
- The playbooks do not start or stop llama.cpp, Job Agent, or Git auto-commit.

## Expected local layout

```text
/home/n3/
├── Models/
│   └── general/
│       └── Qwen3_8B.bash
└── Proj/
    └── job-agent/
        ├── .venv/
        ├── requirements.txt
        └── scripts/start.sh
```

If your paths differ, edit `group_vars/all.yml`.

## 1. Install Ansible

On Debian:

```bash
sudo apt update
sudo apt install ansible
```

## 2. Check configuration

```bash
cd /home/n3/Proj/job-agent/ansible
ansible-inventory --list
ansible localhost -m ping
```

The inventory uses a local connection. No SSH server or remote agent is needed.

## 3. Provision

From the `ansible/` directory:

```bash
ansible-playbook playbooks/site.yml --ask-become-pass
```

Or use the helper from the repository root:

```bash
./ansible/scripts/ansible-setup.sh
```

## 4. Verify

```bash
ansible-playbook playbooks/verify.yml
```

Or:

```bash
./ansible/scripts/ansible-verify.sh
```

## 5. Run the application

Ansible does not own runtime startup. Use the existing launcher:

```bash
/home/n3/Models/general/Launcher.bash
```

## Useful tags

```bash
ansible-playbook playbooks/site.yml --tags system --ask-become-pass
ansible-playbook playbooks/site.yml --tags python --ask-become-pass
ansible-playbook playbooks/site.yml --tags playwright --ask-become-pass
ansible-playbook playbooks/site.yml --tags llm
ansible-playbook playbooks/site.yml --tags job_agent
```

## Dry run

```bash
ansible-playbook playbooks/site.yml --check --diff --ask-become-pass
```

Note: package installation, pip operations and browser installation can have limitations in Ansible check mode. Treat check mode as a preview, not a complete simulation.

## Configuration

Edit `group_vars/all.yml` to change:

- Linux user and home directory
- Job Agent repository path
- Python executable and virtualenv location
- Playwright browser
- llama.cpp launcher path
- Optional GGUF model path
- Expected local LLM endpoint and model identifier

The optional model file path is empty by default because the actual GGUF path can be defined inside `Qwen3_8B.bash`.

## Security and scope

- No passwords, tokens or API keys are stored in this project.
- Do not commit `.env` files, model files, databases, or personal job-search data.
- The playbooks install OS packages with privilege escalation.
- Python dependencies are installed into the project's `.venv`.
- Playwright browser files are installed for the configured Linux user.
- Ansible does not modify the existing Git auto-commit service.
- Ansible does not clone or pull the repository.
- Ansible does not build llama.cpp or download model weights.
- Ansible does not start or stop application processes.

## Notes

The Playwright OS dependency task invokes Playwright's `install-deps` command with privilege escalation. The browser itself is installed as the configured project user so its browser cache is not placed under `/root`.
