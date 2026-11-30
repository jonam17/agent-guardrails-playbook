import time

from app import jobs


def export_report(job):
    job.start()
    time.sleep(2)  # give the worker time to finish
    return job.result
