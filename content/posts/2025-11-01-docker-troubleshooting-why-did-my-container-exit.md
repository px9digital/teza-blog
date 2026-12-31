---
title: Docker troubleshooting: why did my container exit?
date: 2025-11-01
studied: November 2025
tags: docker, containers, troubleshooting, linux
---

You start a container, Docker prints a long ID, and everything looks fine. Then you check, and nothing is running. These are my notes on finding out why, with the commands I use most.

## The container that wasn't there

```bash
docker run -d -P mysql:5.7
docker ps
```

`docker ps` comes back empty. That's because it only lists containers that are **running**. Add `-a` to see all of them:

```bash
docker ps -a
```

There it is, with a status of `Exited (1)`. The container was created and started, then the process inside it stopped. A container only lives as long as its main process.

The number in brackets is the exit code. `0` means the process finished normally. Anything else is worth a look.

## Ask the logs

Copy the container's ID or name from `docker ps -a`, then:

```bash
docker logs <container-id>
```

Use the container here, **not the image name**. One image can have many containers, and each has its own logs.

For MySQL, the log tells you what's wrong: the database isn't set up yet, and no root password option was given. It even lists the variables you can set. So give it one:

```bash
docker run -d -P --name mydb -e MYSQL_ROOT_PASSWORD='change-me' mysql:5.7
docker ps
```

Now it stays up. `-P` publishes the image's ports on random host ports, and `docker port mydb` shows which ones.

Two notes on that command. A password typed there ends up in your shell history and in `docker inspect`, so it's fine for a test and not for production. And MySQL 5.7 is past its end of life, so use a supported version for anything new.

## If the logs don't explain it

```bash
docker inspect <container-id>
docker inspect -f '{{.State.ExitCode}} {{.State.OOMKilled}} {{.State.Error}}' <container-id>
```

The first prints everything about the container: its settings, network, mounts and state. The second picks out the exit code, whether it ran out of memory, and any start error. `docker inspect` works on images too.

## Look inside a running container

```bash
docker exec -it myweb /bin/bash
```

You're now in the container. If it says bash isn't found, try `/bin/sh`, because small images often leave bash out.

To see the processes, you'd normally run:

```bash
ps -ef
```

Many images don't include `ps` either. You don't need to install it. Leave the container and ask Docker from the host:

```bash
docker top myweb
```

`docker exec` only works while the container is running. If it has exited, go back to `docker logs`.

## Permission denied without sudo?

On Linux, your user needs to be in the `docker` group. On an Ubuntu server where the user is `ubuntu`:

```bash
sudo usermod -aG docker ubuntu
grep docker /etc/group
```

Log out and back in for it to take effect. Keep the `-a`: without it, `usermod` replaces the user's other groups instead of adding one. You could edit `/etc/group` by hand, but `usermod` is safer, because a typo in that file can cause its own problems.

Be careful who you add. Anyone in the `docker` group can effectively get root on that machine.

## Clean up in order

```bash
docker stop <container-id>    # stop the container
docker rm <container-id>      # remove the container
docker rmi nginx              # remove the image
```

The order matters. Docker won't remove a running container, or an image that a container still uses, unless you force it.

## The commands on one page

| Command | What it does |
|---|---|
| `docker images` | Lists the images on this machine |
| `docker run` | Creates and starts a **new** container every time |
| `docker ps` | Lists running containers |
| `docker ps -a` | Lists all containers, including stopped ones |
| `docker logs` | Shows what the container printed |
| `docker inspect` | Shows the details of a container or image |
| `docker exec` | Runs a command in a running container |
| `docker top` | Shows a container's processes from the host |
| `docker start`, `stop`, `restart` | Controls a container you already have |
| `docker rm` | Removes a container |
| `docker rmi` | Removes an image |

## The short version

1. **Not in `docker ps`?** Run `docker ps -a`.
2. **It says `Exited`?** Run `docker logs` on the container.
3. **Still not clear?** Run `docker inspect` and check the exit code.
4. **Running, but not behaving?** Go in with `docker exec`.

Most of the time you'll have the answer by step 2.
