from pathlib import Path


def test_expected_files_exist():
    root = Path(__file__).resolve().parents[1]
    for rel in [
        'run_pipeline.py',
        'launch_all.py',
        'run_api.py',
        'api/main.py',
        'database/vector_database.py',
        'frontend/src/App.jsx',
        'forecast_engine/vector_forecast.py',
    ]:
        assert (root / rel).exists(), rel
