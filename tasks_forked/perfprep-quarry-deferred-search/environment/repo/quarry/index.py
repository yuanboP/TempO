
"""Indexes."""


class Index:
    """A term -> document-id index over one corpus."""

    def __init__(self, name, postings):
        self.name = name
        self.postings = postings

    def lookup(self, term):
        return list(self.postings.get(term, ()))

    def terms(self):
        return list(self.postings)

    def __len__(self):
        return len(self.postings)


def build_index(spec):
    """Build the index a spec describes."""
    postings = {}
    for doc_id, text in spec["documents"]:
        for word in text.split():
            key = word.strip(".,;:!?").lower()
            if not key:
                continue
            bucket = postings.setdefault(key, [])
            if doc_id not in bucket:
                bucket.append(doc_id)
    for key in list(postings):
        postings[key] = sorted(postings[key])
    return Index(spec["name"], postings)
