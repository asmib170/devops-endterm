# Practice Ready — DevOps Deployment Demo

DevOps 1 (STDE202) end-term project by Asmi Battoo.

## Purpose

Deploy a small Practice Ready demonstration app on an Ubuntu VM,
manage it as a service, secure access, and automate setup and monitoring.

## Planned architecture

nginx will receive HTTP requests and forward them to a Flask application
served by Gunicorn on the loopback interface. systemd will manage the
application under a dedicated service account.

## Repository structure

- app/: application source
- scripts/: setup and monitoring scripts
- configs/: service and server configuration
- docs/: deployment notes and evidence

## Project status

Application, health endpoint, systemd deployment, nginx proxy, SSH hardening, firewall, and scheduled monitoring verified on the project VM. Setup reapplication passed; fresh-VM verification remains pending.
