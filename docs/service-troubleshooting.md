# Controlled application failure and recovery

## Aim

Understand how an unavailable application affects requests passing
through nginx, and identify the failing component using evidence.

## Fault introduced

I deliberately stopped the application:

    sudo systemctl stop practice-ready

This was an intentional administrative stop, so Restart=on-failure
did not automatically restart it.

## Symptoms and diagnosis

1. Requesting http://127.0.0.1/health returned HTTP 502 Bad Gateway.
2. systemctl is-active nginx returned active.
3. systemctl is-active practice-ready returned inactive.
4. ss showed nginx listening on port 80, with no listener on port 8000.
5. The nginx error log reported Connection refused while connecting
   to upstream http://127.0.0.1:8000/health.

The request reached nginx successfully. However, nginx could not
connect to Gunicorn because the application service was stopped.
These checks located the failure at the upstream application.

## Recovery

I started the application again:

    sudo systemctl start practice-ready

The service became active, and requesting /health through nginx
returned HTTP 200 with {"status":"ok"}.

## What I learned

A running reverse proxy does not guarantee that its upstream application
is available. I used the HTTP response, service states, listening ports,
and error log together to identify the cause.

## Additional configuration issue

During the initial systemd deployment, Gunicorn attempted to create
its optional control socket under /opt/practice-ready/.gunicorn.
ProtectSystem=strict made that location read-only inside the service.

The application still returned HTTP 200, but startup logged an error.
I added --no-control-socket because systemd manages this deployment.
After restarting, the new startup logs had no control-server error,
and the health endpoint continued to return HTTP 200.
