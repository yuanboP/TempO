
"""Bulk imports."""


def enqueue_batch(queue, tasks):
    """Put a whole list of tasks on the journal in one go."""
    return queue.journal.append(tasks)


def import_file(queue, lines, make):
    """Turn a file's lines into tasks and enqueue them together."""
    return enqueue_batch(queue, [make(line) for line in lines])
