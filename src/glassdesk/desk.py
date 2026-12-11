from .checks import api as checks, reports as inspections
from .journal import Journal
from .orders import api as orders, reports as layout
from .plates import api as plates, reports as fabrication
from .seats import api as seats, reports as gate
from .survey import api as survey, reports as calibration
from .sweeps import api as sweeps, reports as counts
from .takes import api as takes, reports as dispatch
from .values import missing


WORK = {
    'book': (orders.book, 'register a glass and its ordered cuts'),
    'manifest': (orders.manifest, 'read the physical order and coordinate register'),
    'cuts': (orders.cuts, 'find cuts in a window of glass positions'),
    'division': (layout.division, 'find engraved marks around a glass position'),
    'workload': (layout.workload, 'show repeated cuts at the same location'),
    'movements': (orders.movements, 'read the movements of this glass'),
    'sweep': (sweeps.upload, 'receive one identified camera sweep'),
    'passes': (sweeps.passes, 'read the recorded sweep passes for this seat'),
    'witnesses': (sweeps.witnesses, 'show original usable measurements at each mark'),
    'coverage': (counts.coverage, 'count independent sweeps and missing marks'),
    'repeatability': (counts.repeatability, 'read the range at each mark across passes'),
    'diagnose': (survey.inspect, 'classify the sweeps from one camera seat'),
    'calibrate': (survey.certify, 'issue a scale certificate from the sweep evidence'),
    'bench': (survey.bench, 'file a guide from the manual optical bench'),
    'reading': (calibration.reading, 'read the position predicted by a certificate'),
    'certificates': (calibration.logbook, 'list sealed certificates'),
    'install': (seats.install, 'install a certified camera seat and its opening'),
    'active': (seats.status, 'read the active opening at the current or requested step'),
    'seat-history': (seats.seat_history, 'see historical camera installations'),
    'sight': (gate.sight, 'check native positions against the current opening'),
    'travel': (gate.travel, 'report widths and midpoints of installed openings'),
    'press': (plates.manual, 'press a manually specified guide plate'),
    'release': (plates.release, 'press the standard automatic plate'),
    'plate': (plates.mounted, 'read the mounted plate and bench cut inventory'),
    'die': (fabrication.die, 'inspect the marked face and sample impression of the die'),
    'seal': (fabrication.seal, 'recalculate the mounted plate seal'),
    'prepare': (takes.prepare, 'prepare a pickup and show its real impression'),
    'pick': (takes.pick, 'take one real impression under a token'),
    'receipt': (takes.receipt, 'read a completed pickup'),
    'picked': (takes.picked, 'list physical impressions that have left the bench'),
    'media': (dispatch.media, 'use a reader on an archived impression'),
    'packing': (dispatch.packing, 'reconcile pickup count and actual bytes'),
    'audit': (checks.audit, 'recheck historical impressions against the installed seat'),
    'scan': (checks.scan, 'find physical impressions by native position or step'),
    'inventory': (inspections.inventory, 'show pickup status in physical cut order'),
    'extent': (inspections.extent, 'show the extreme positions of the delivered impressions'),
    'traverses': (layout.runs, 'partition cut orders by adjacent engraved marks'),
    'spans': (layout.gaps, 'inspect physical spacing and workload along the glass'),
    'compare-passes': (counts.correspond, 'compare matched mark readings across two passes'),
    'blind-runs': (counts.occlusions, 'distinguish masked and absent runs of marks'),
    'compare-certificates': (calibration.disagreement, 'compare certificates from one camera seat'),
    'tick-travel': (calibration.directed_ticks, 'measure contiguous native intervals'),
    'clearance': (gate.clearance, 'check clearance for a native footprint'),
    'opening-change': (gate.installation_delta, 'inspect a historical opening replacement'),
    'opening-witnesses': (gate.witness, 'check directly witnessed marks against the opening'),
    'plate-layout': (fabrication.layout, 'read coverage against the registered cuts'),
    'plate-window': (fabrication.window, 'inspect the original bench-native cut window'),
    'test-impression': (fabrication.impression_probe, 'read an actual bench media specimen'),
    'receiving-ledger': (dispatch.receiver_ledger, 'show actual native positions received by each endpoint'),
    'cut-history': (dispatch.history_for_cut, 'trace a cut from order to receipt'),
    'opening-receipts': (dispatch.opening_receipts, 'read pickup records by cited opening'),
    'provenance': (inspections.provenance, 'bind archived media to its seat evidence'),
    'stock-residual': (inspections.stock_residual, 'predict which unissued cuts fit now'),
    'locations': (layout.amendments, 'show orders grouped by the glass mark they share'),
    'paired-extent': (counts.paired_extent, 'read exact bounds of the observed pass discrepancies'),
    'pass-map': (counts.complete_map, 'classify complete and partial camera passes'),
    'seat-bounds': (gate.record_bounds, 'find shared clearance across visits to one seat'),
    'specimen-strip': (fabrication.impressions, 'decode a set of bench specimens with one reader'),
    'plate-usage': (dispatch.plate_usage, 'reconcile work by glass mark'),
    'installation-takes': (inspections.discontinuity, 'group actual takes by installation at pickup'),
    'native-brackets': (calibration.brackets, 'find directly evidenced marks around a native coordinate'),
}
WRITING = frozenset(('book', 'sweep', 'calibrate', 'bench', 'install', 'press', 'release', 'pick'))


class Desk:
    def __init__(self, path, *, journal=None):
        self.path = path
        self.journal = journal

    def run(self, command, arguments):
        if command not in WORK:
            raise missing('desk command')
        if self.journal is not None:
            return self.run_in(self.journal, command, arguments)
        with Journal(self.path) as log:
            return self.run_in(log, command, arguments)

    @staticmethod
    def run_in(log, command, arguments):
        with log.scope(command in WRITING):
            return WORK[command][0](log, arguments)
