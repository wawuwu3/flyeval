"""Portable offline replay of an extracted experiment bundle. No API calls."""
import importlib.util
from pathlib import Path

root=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('replayed_experiment',root/'experiment.py')
experiment=importlib.util.module_from_spec(spec);spec.loader.exec_module(experiment)
experiment.OUT=root
def forbid_api(*args,**kwargs):
    raise RuntimeError('Offline replay forbids API/PHP calls.')
experiment.php=forbid_api
experiment.report()
if (root/'ablation/manifest.json').exists():
    spec=importlib.util.spec_from_file_location('replayed_ablation',root/'ablation_experiment.py')
    ablation=importlib.util.module_from_spec(spec);spec.loader.exec_module(ablation)
    ablation.EXP.php=forbid_api
    ablation.report()
spec=importlib.util.spec_from_file_location('replayed_analysis',root/'analyse_results.py')
analysis=importlib.util.module_from_spec(spec);spec.loader.exec_module(analysis)
analysis.OUT=root
analysis.main()
if (root/'ablation/manifest.json').exists():
    spec=importlib.util.spec_from_file_location('replayed_ablation_diagnostics',root/'ablation_diagnostics.py')
    diagnostics=importlib.util.module_from_spec(spec);spec.loader.exec_module(diagnostics)
    diagnostics.PARENT=root
    diagnostics.main()
