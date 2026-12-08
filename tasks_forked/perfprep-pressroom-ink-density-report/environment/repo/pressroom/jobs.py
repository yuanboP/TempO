"""Job, form and page records."""


class Page:
    def __init__(self, number, stock, coverage):
        self.number = number
        self.stock = stock
        self.coverage = coverage

    def __repr__(self):
        return "Page(%r, %r)" % (self.number, self.stock)


class Form:
    def __init__(self, name, stock, pages):
        self.name = name
        self.stock = stock
        self.pages = list(pages)


class Job:
    def __init__(self, job_id, press_id, pages, forms=None):
        self.job_id = job_id
        self.press_id = press_id
        self.pages = list(pages)
        self.forms = list(forms or [])

    def stocks(self):
        return sorted({page.stock for page in self.pages})


def uniform_job(job_id, press_id, stock_code, count, coverage=0.4):
    pages = [Page(i + 1, stock_code, coverage) for i in range(count)]
    return Job(job_id, press_id, pages)
