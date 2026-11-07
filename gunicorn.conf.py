# Ein Prozess mit Threads: die Anmeldesperre zählt prozessweit unter einer Sperre,
# SQLite verträgt keine vielen schreibenden Prozesse.
wsgi_app = "app:create_app()"
bind = "0.0.0.0:8000"
workers = 1
threads = 4
timeout = 30
graceful_timeout = 20
worker_tmp_dir = "/tmp"
accesslog = "-"
# Keine Query-Strings im Log (Suchbegriffe)
access_log_format = '%(h)s "%(m)s %(U)s %(H)s" %(s)s %(B)s %(M)sms'
limit_request_line = 4094
