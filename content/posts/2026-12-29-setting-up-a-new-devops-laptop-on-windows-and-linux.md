---
title: Setting up a new DevOps laptop on Windows and Linux
date: 2026-12-29
tags: devops, aws, kubernetes, terraform, linux
---

It's day one. Someone hands you a laptop with nothing on it, and by the afternoon you need to clone a repo, run a Terraform plan and look at a Kubernetes cluster.

This is the order I'd do it in, starting with VS Code. There's one section for Windows and one for Ubuntu, so pick yours and skip the other.

**What you'll end up with:**

- VS Code and its extensions
- Git and the GitHub CLI
- AWS CLI and the Session Manager plugin
- Terraform
- Docker
- kubectl, Helm and kind (a small practice cluster)
- Python and jq

If it's a work laptop, check what you're allowed to install first. You may need IT for admin rights.

## Windows

You need Windows 11, or an up-to-date Windows 10. Both come with `winget`, the built-in package manager. Open **PowerShell** from the Start menu and check it's there:

```powershell
winget --version
```

### 1. VS Code

```powershell
winget install --id Microsoft.VisualStudioCode -e
```

Close PowerShell and open VS Code. Press **Ctrl + `** to open its terminal. Everything from here happens in that terminal.

```powershell
code --install-extension hashicorp.terraform
code --install-extension ms-python.python
code --install-extension redhat.vscode-yaml
code --install-extension ms-kubernetes-tools.vscode-kubernetes-tools
code --install-extension ms-azuretools.vscode-containers
code --install-extension github.vscode-github-actions
```

### 2. The command-line tools

```powershell
winget install --id Git.Git -e
winget install --id GitHub.cli -e
winget install --id Amazon.AWSCLI -e
winget install --id Amazon.SessionManagerPlugin -e
winget install --id Hashicorp.Terraform -e
winget install --id Kubernetes.kubectl -e
winget install --id Helm.Helm -e
winget install --id Kubernetes.kind -e
winget install --id Python.Python.3.13 -e
winget install --id jqlang.jq -e
```

Now **close VS Code completely and open it again**. A terminal that's already open doesn't know about the new tools, and this is the most common reason for "command not found".

### 3. Docker

Docker Desktop runs on WSL 2, which is Linux inside Windows. Open PowerShell **as administrator** for this one:

```powershell
wsl --install
```

Restart the laptop, then:

```powershell
winget install --id Docker.DockerDesktop -e
```

Start Docker Desktop once and wait until it says it's running. It's free for personal use, but larger companies need a paid plan, so ask before installing it at work.

### 4. Check it all

```powershell
code --version
git --version
gh --version
aws --version
session-manager-plugin --version
terraform version
docker version
kubectl version --client
helm version
kind version
python --version
jq --version
```

Now skip to **Sign in to everything**.

## Linux (Ubuntu)

These commands are for Ubuntu 24.04 or newer on a normal Intel or AMD laptop. Open the terminal with **Ctrl + Alt + T**.

### 1. The basics

```bash
sudo apt update
sudo apt install -y curl wget gpg unzip git jq ca-certificates python3 python3-venv python3-pip
sudo install -m 0755 -d /etc/apt/keyrings
```

### 2. VS Code

```bash
curl -fsSL https://packages.microsoft.com/keys/microsoft.asc | sudo gpg --dearmor --yes -o /etc/apt/keyrings/microsoft.gpg
echo "deb [arch=amd64 signed-by=/etc/apt/keyrings/microsoft.gpg] https://packages.microsoft.com/repos/code stable main" | sudo tee /etc/apt/sources.list.d/microsoft.list
sudo apt update
sudo apt install -y code
```

If the VS Code installer asks whether to add Microsoft's repository, say no. You've just added it.

Open VS Code and press **Ctrl + `** for its terminal. Do the rest from there.

```bash
code --install-extension hashicorp.terraform
code --install-extension ms-python.python
code --install-extension redhat.vscode-yaml
code --install-extension ms-kubernetes-tools.vscode-kubernetes-tools
code --install-extension ms-azuretools.vscode-containers
code --install-extension github.vscode-github-actions
```

### 3. GitHub CLI

```bash
curl -fsSL https://cli.github.com/packages/githubcli-archive-keyring.gpg | sudo tee /etc/apt/keyrings/githubcli.gpg > /dev/null
echo "deb [arch=amd64 signed-by=/etc/apt/keyrings/githubcli.gpg] https://cli.github.com/packages stable main" | sudo tee /etc/apt/sources.list.d/githubcli.list
sudo apt update
sudo apt install -y gh
```

### 4. AWS CLI and Session Manager plugin

```bash
cd /tmp
curl -fsSL "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o awscliv2.zip
unzip -q awscliv2.zip
sudo ./aws/install --update

curl -fsSL "https://s3.amazonaws.com/session-manager-downloads/plugin/latest/ubuntu_64bit/session-manager-plugin.deb" -o session-manager-plugin.deb
sudo dpkg -i session-manager-plugin.deb
cd ~
```

### 5. Terraform

```bash
curl -fsSL https://apt.releases.hashicorp.com/gpg | sudo gpg --dearmor --yes -o /etc/apt/keyrings/hashicorp.gpg
echo "deb [arch=amd64 signed-by=/etc/apt/keyrings/hashicorp.gpg] https://apt.releases.hashicorp.com $(. /etc/os-release && echo $VERSION_CODENAME) main" | sudo tee /etc/apt/sources.list.d/hashicorp.list
sudo apt update
sudo apt install -y terraform
```

### 6. Docker

```bash
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor --yes -o /etc/apt/keyrings/docker.gpg
echo "deb [arch=amd64 signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo $VERSION_CODENAME) stable" | sudo tee /etc/apt/sources.list.d/docker.list
sudo apt update
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
sudo usermod -aG docker $USER
```

That last line lets you run Docker without `sudo`. **Log out and back in** for it to work. It also gives your user root-level power over the machine, so only do it on your own laptop, never on a shared server.

### 7. kubectl, Helm and kind

```bash
curl -fsSL https://pkgs.k8s.io/core:/stable:/v1.38/deb/Release.key | sudo gpg --dearmor --yes -o /etc/apt/keyrings/kubernetes.gpg
echo "deb [signed-by=/etc/apt/keyrings/kubernetes.gpg] https://pkgs.k8s.io/core:/stable:/v1.38/deb/ /" | sudo tee /etc/apt/sources.list.d/kubernetes.list
sudo apt update
sudo apt install -y kubectl

curl -fsSL https://raw.githubusercontent.com/helm/helm/main/scripts/get-helm-4 -o /tmp/get_helm.sh
bash /tmp/get_helm.sh

curl -fsSL https://github.com/kubernetes-sigs/kind/releases/download/v0.33.0/kind-linux-amd64 -o /tmp/kind
sudo install -m 0755 /tmp/kind /usr/local/bin/kind
```

Change `v1.38` to match your cluster. kubectl is supported one minor version either side of it.

### 8. Check it all

```bash
code --version
git --version
gh --version
aws --version
session-manager-plugin --version
terraform version
docker version
kubectl version --client
helm version
kind version
python3 --version
jq --version
```

## Sign in to everything

The rest is the same on Windows and Linux.

### Git and GitHub

Use the same email address as your GitHub account:

```bash
git config --global user.name "Your Name"
git config --global user.email "you@example.com"
git config --global init.defaultBranch main
gh auth login
```

Choose **GitHub.com**, **HTTPS** and **Login with a web browser**. It sets up Git's sign-in too, so you don't need to create a token by hand.

Now clone something to prove it works:

```bash
gh repo clone YOUR-ORG/YOUR-REPO
cd YOUR-REPO
code .
```

### AWS

If your company uses IAM Identity Center, which is the login page that lists your accounts:

```bash
aws configure sso
```

It asks for a start URL and a region, which your team will have. Give the profile a clear name like `dev`, then:

```bash
aws sso login --profile dev
aws sts get-caller-identity --profile dev
```

If you sign in to the console with a username and password instead, use `aws login`. It opens the browser and gives you temporary credentials.

Either way, **don't put long-lived access keys on the laptop**. Keys in a file don't expire, and laptops get lost.

`get-caller-identity` is worth remembering. It tells you which account you're in before you change something in the wrong one.

## Prove it works

Make a small Kubernetes cluster on the laptop. Docker needs to be running:

```bash
kind create cluster --name test
kubectl get nodes
kubectl create deployment web --image=nginx
kubectl get pods
```

When the pod says `Running`, then Docker, kind and kubectl are all working together. Clean up with:

```bash
kind delete cluster --name test
```

## If something doesn't work

- **"Command not found" straight after installing:** close VS Code completely and open it again.
- **"Permission denied" from Docker on Linux:** you haven't logged out and in since the `usermod` line.
- **"Cannot connect to the Docker daemon" on Windows:** Docker Desktop isn't running.
- **"Running scripts is disabled on this system" in PowerShell:** this often shows up when you activate a Python environment. Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`. On a work laptop, ask first.
- **AWS says your token has expired:** run `aws sso login --profile dev` again. It's normal, not broken.
- **kubectl shows the wrong cluster:** run `kubectl config current-context`. Check this before you delete anything.

## Keeping it up to date

On Windows:

```powershell
winget upgrade --all
```

On Ubuntu:

```bash
sudo apt update && sudo apt upgrade
```

On Ubuntu that doesn't cover the AWS CLI, the Session Manager plugin, Helm or kind. Run their install steps again when you want a newer version.

One caution: don't upgrade Terraform in the middle of a piece of work. Check which version your team uses, because a newer one can leave everyone else unable to run the same code.

I checked these package names and download links on 29 December 2026. If one has moved since, the tool's own install page is the place to look.
