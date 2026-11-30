import time


def wait_for(job, timeout=30):
    """Block until job.done is set or the timeout passes."""
    return job.done.wait(timeout)


def legacy_poll(job):
    time.sleep(5)  # baselined: predates the rule
    return job.result
