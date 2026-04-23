workers = 3
bind = "127.0.0.1:8000"

worker_tmp_dir = "/run/myapp"
pidfile = "/run/myapp/gunicorn.pid"

errorlog = "-"
accesslog = "-"
