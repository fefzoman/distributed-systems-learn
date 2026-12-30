"""Build the offline HTML reader from the ordered lesson metadata and HTML fragments."""
import argparse
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIVE = {"DS01", "DS03", "DS06", "DS09", "DS10", "DS11", "DS12", "DS13", "DS14", "DS15", "DS20", "DS21", "DS22"}


def modules():
    # Stable ID, intensive week (+ for optional study), title, practical outcome.
    return [
        ('DS01', '9', 'System models and partial failure',
         'Draw API, queue, worker, store and verifier boundaries. Identify ambiguous outcomes.'),
        ('DS02', '9', 'Time and ordering',
         'Separate wall time, monotonic duration, causal ordering and logical clocks.'),
        ('DS03', '9', 'Network uncertainty',
         'Compare delayed, dropped and refused requests. Explain the limits of timeout-based failure detection.'),
        ('DS04', '9', 'Consistency',
         'Test stale reads, read-your-writes and monotonic reads against a delayed replica model.'),
        ('DS05', '9', 'CAP and PACELC',
         'Defend a choice during a partition and a separate latency trade-off in normal operation.'),
        ('DS06', '9', 'Replication',
         'Compare synchronous and asynchronous acknowledgement and measure lag after a write.'),
        ('DS07', '+', 'Partitioning and sharding',
         'Choose a key, provoke skew and design rebalancing without losing identity.'),
        ('DS08', '+', 'Quorums and consensus',
         'Calculate intersecting replica sets and explain which additional guarantees the protocol needs.'),
        ('DS09', '+', 'Raft and leader election',
         'Trace terms, log replication, majority commit and the effect of losing quorum in etcd.'),
        ('DS10', '10', 'Locks, leases and fencing',
         'Pause a worker across lease expiry and reject its stale write with a version check.'),
        ('DS11', '10', 'Transactions and isolation',
         'Reproduce an anomaly in two PostgreSQL sessions. Compare isolation, locking and retry choices.'),
        ('DS12', '+', '2PC and sagas',
         'Trace a coordinator failure and design a compensating operation for a multi-service workflow.'),
        ('DS13', '10', 'Message delivery',
         'Compare acknowledgement before and after commit. Trace Kafka offsets and consumer redelivery.'),
        ('DS14', '10', 'Idempotency',
         'Enforce a stable business key. Return identical results on retries and surface payload conflicts.'),
        ('DS15', '10', 'Outbox and CDC',
         'Commit state and publication intent together. Test redelivery at the downstream consumer.'),
        ('DS16', '9', 'Timeouts and retries',
         'Propagate a total deadline, cap attempts and randomize backoff. Classify permanent errors.'),
        ('DS17', '11', 'Backpressure',
         'Bound a queue and worker pool. Measure refusal, queue age and cancellation under saturation.'),
        ('DS18', '11', 'Circuit breakers and bulkheads',
         'Isolate dependency pools and compare closed, open and half-open recovery.'),
        ('DS19', '11', 'Cascading failures',
         'Quantify retry amplification and prevent a slow dependency from exhausting healthy capacity.'),
        ('DS20', '10', 'Integrity and replay',
         'Reconcile source keys, multiplicities and amounts. Repair missing intervals without erasing historical misses.'),
        ('DS21', '10', 'Backup and restoration',
         'Restore a clean target, replay retained inputs and measure verified recovery time and lost data.'),
        ('DS22', '12', 'Resilience testing',
         'Inject one failure at a time, then combine two. Capture the control, stop rule, mitigation and retest.'),
    ]


def build():
    rows = [row for row in modules() if (ROOT / "lessons" / f"{row[0]}.html").is_file()]
    nav, weeks, intensive, lessons, options = [], [], [], [], []
    groups = {"DS01": "Models & guarantees", "DS07": "Distribution & coordination",
              "DS11": "Effects & replay", "DS16": "Load & recovery"}
    for i, (key, week, title, outcome) in enumerate(rows):
        if key in groups:
            if nav:
                nav.append("</ul>")
            nav.append(f"<p>{groups[key]}</p><ul>")
        nav.append(f'<li><a href="#{key}">{key} · {escape(title)} {"(+)" if week == "+" else ""}</a></li>')
        fragment = (ROOT / "lessons" / f"{key}.html").read_text()
        previous = f'<a data-step="prev" rel="prev" href="#{rows[i-1][0]}">← Previous: {rows[i-1][0]}</a>' if i else '<a data-step="prev" href="#home">← Overview</a>'
        following = f'<a data-step="next" rel="next" href="#{rows[i+1][0]}">Next: {rows[i+1][0]} →</a>' if i+1 < len(rows) else '<a data-step="next" href="#tracker">Record your evidence →</a>'
        lessons.append(f'<article id="{key}" class="lesson" data-week="{week}" tabindex="-1" aria-labelledby="{key}-title">'
                       f'<p class="eyebrow">{key} · {"Further study" if week == "+" else "Week " + week}</p>'
                       f'<h2 id="{key}-title">{escape(title)}</h2><p><strong>Outcome:</strong> {escape(outcome)}</p>'
                       f'<p class="links"><a href="#{key}-lab">Experiment</a> <a href="#{key}-assess">Assessment</a></p>'
                       f'{fragment}<footer class="links">{previous} <a href="#tracker" data-record="{key}">Record evidence</a> {following}</footer></article>')
        options.append(f'<option value="{key}" data-live="{str(key in LIVE).lower()}">{key} · {escape(title)}</option>')
    for week in sorted({w for _, w, _, _ in rows if w != "+"}, key=int):
        links = "".join(f'<li><a href="#{key}">{key} · {escape(title)}</a></li>' for key, w, title, _ in rows if w == week)
        weeks.append(f'<h3 id="week-{week}">Week {week}</h3><ol>{links}</ol>')
        intensive.append(f'<p>Week {week}</p><ul>{links}</ul>')
    page = (ROOT / "assets/shell.html").read_text()
    for name, content in (("NAV", nav + ["</ul>"]), ("INTENSIVE", intensive), ("WEEKS", weeks),
                          ("LESSONS", lessons), ("OPTIONS", options)):
        page = page.replace(f"<!--{name}-->", "\n".join(content))
    return page


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    page = ROOT / "index.html"
    if args.check:
        if page.read_text() != build():
            raise SystemExit("index.html is stale: run make build")
    else:
        page.write_text(build())
