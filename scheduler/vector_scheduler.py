# ============================================================
# vector_scheduler.py — Autonomous Pipeline Controller
# PROJECT OBSIDIAN VECTOR — SURVEILLANCE ENGINE
# ============================================================

from __future__ import annotations

import datetime
import os
import sys
import threading

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api.activity import log_activity
from configs.settings import (
    FORECAST_REFRESH_HOURS,
    FUNDAMENTAL_REFRESH_HOURS,
    MACRO_REFRESH_HOURS,
    PRICE_REFRESH_MINUTES,
    SCHEDULE_INTERVAL_HOURS,
)
from utils.runtime_bootstrap import ensure_runtime_dependencies

RUN_LOCK = threading.Lock()


def get_module(path: str):
    import importlib
    return importlib.import_module(path)


def _log_pipeline_event(action: str, title: str, status: str = 'ok', reason: str | None = None, payload: dict | None = None):
    log_activity(
        event_type='system',
        action=action,
        page_source='scheduler',
        entity_type='pipeline',
        title=title,
        status=status,
        reason=reason,
        new_value=payload,
    )




def _try_begin_run(run_label: str) -> bool:
    acquired = RUN_LOCK.acquire(blocking=False)
    if not acquired:
        print(f'[vector_scheduler] Skipping {run_label}: another refresh is already running.')
        _log_pipeline_event('refresh_skipped', f'{run_label} skipped', status='warning', reason='another_refresh_running', payload={'mode': run_label})
    return acquired


def _end_run():
    if RUN_LOCK.locked():
        RUN_LOCK.release()

def _run_phase(module_path: str, phase_name: str) -> None:
    mod = get_module(module_path)
    mod.run()
    log_activity(
        event_type='system',
        action='pipeline_phase_completed',
        page_source='scheduler',
        entity_type='pipeline_phase',
        entity_id=module_path,
        title=phase_name,
        new_value={'phase': phase_name, 'module': module_path},
    )


def run_pipeline() -> None:
    if not _try_begin_run('full_pipeline'):
        return
    started_at = datetime.datetime.now()
    print('\n' + '=' * 60)
    print(f'  OBSIDIAN VECTOR — FULL RUN STARTED: {started_at}')
    print('=' * 60)
    ensure_runtime_dependencies(['yfinance', 'pandas-datareader'])
    _log_pipeline_event('pipeline_started', 'Full pipeline run started', payload={'mode': 'full', 'started_at': started_at.isoformat()})

    phases = [
        ('Phase 1 - Ingest', 'data_pipeline.vector_ingest'),
        ('Phase 2 - Clean', 'data_pipeline.vector_pipeline'),
        ('Phase 3 - Analytics', 'analytics_engine.vector_analytics'),
        ('Phase 4 - Scoring', 'scoring_engine.vector_scoring'),
        ('Phase 5 - Forecast', 'forecast_engine.vector_forecast'),
        ('Phase 6 - Policy', 'policy_engine.vector_policy'),
        ('Phase 7 - Alerts', 'alerts_engine.vector_alerts'),
    ]

    for phase_name, mod_path in phases:
        try:
            print(f"[{datetime.datetime.now().strftime('%H:%M:%S')}] Executing: {phase_name} ({mod_path})")
            _run_phase(mod_path, phase_name)
            print(f"[{datetime.datetime.now().strftime('%H:%M:%S')}] OK - {phase_name} completed")
        except Exception as exc:
            print(f'\n[!!!] FATAL ERROR IN {phase_name}: {exc}')
            _log_pipeline_event('pipeline_failed', phase_name, status='error', reason=str(exc), payload={'mode': 'full', 'failed_phase': mod_path})
            _end_run()
            return

    ended_at = datetime.datetime.now()
    print('\n' + '=' * 60)
    print(f'  OBSIDIAN VECTOR — FULL RUN SUCCESS: {ended_at}')
    print('=' * 60 + '\n')
    _log_pipeline_event('pipeline_completed', 'Full pipeline run completed', payload={'mode': 'full', 'ended_at': ended_at.isoformat()})
    _end_run()


def run_market_refresh() -> None:
    if not _try_begin_run('market_refresh'):
        return
    started_at = datetime.datetime.now()
    print(f"\n[vector_scheduler] Market refresh started: {started_at}")
    _log_pipeline_event('market_refresh_started', 'Market refresh started', payload={'mode': 'market', 'started_at': started_at.isoformat()})
    phases = [
        ('Price Refresh', 'data_pipeline.vector_ingest', 'run_market_refresh'),
        ('Phase 2 - Clean', 'data_pipeline.vector_pipeline', 'run'),
        ('Phase 3 - Analytics', 'analytics_engine.vector_analytics', 'run'),
        ('Phase 4 - Scoring', 'scoring_engine.vector_scoring', 'run'),
        ('Phase 5 - Forecast', 'forecast_engine.vector_forecast', 'run'),
        ('Phase 6 - Policy', 'policy_engine.vector_policy', 'run'),
        ('Phase 7 - Alerts', 'alerts_engine.vector_alerts', 'run'),
    ]
    for phase_name, mod_path, fn_name in phases:
        try:
            mod = get_module(mod_path)
            getattr(mod, fn_name)()
            log_activity(event_type='system', action='market_refresh_phase_completed', page_source='scheduler', entity_type='pipeline_phase', entity_id=mod_path, title=phase_name, new_value={'phase': phase_name, 'module': mod_path})
        except Exception as exc:
            print(f'[vector_scheduler] market refresh failed in {phase_name}: {exc}')
            _log_pipeline_event('market_refresh_failed', phase_name, status='error', reason=str(exc), payload={'mode': 'market', 'failed_phase': mod_path})
            _end_run()
            return
    _log_pipeline_event('market_refresh_completed', 'Market refresh completed', payload={'mode': 'market', 'ended_at': datetime.datetime.now().isoformat()})
    _end_run()


def run_macro_refresh() -> None:
    if not _try_begin_run('macro_refresh'):
        return
    started_at = datetime.datetime.now()
    print(f"\n[vector_scheduler] Macro refresh started: {started_at}")
    _log_pipeline_event('macro_refresh_started', 'Macro refresh started', payload={'mode': 'macro', 'started_at': started_at.isoformat()})
    try:
        ingest = get_module('data_pipeline.vector_ingest')
        ingest.ingest_fred_macro()
        policy = get_module('policy_engine.vector_policy')
        policy.run()
        alerts = get_module('alerts_engine.vector_alerts')
        alerts.run()
        _log_pipeline_event('macro_refresh_completed', 'Macro refresh completed', payload={'mode': 'macro', 'ended_at': datetime.datetime.now().isoformat()})
    except Exception as exc:
        _log_pipeline_event('macro_refresh_failed', 'Macro refresh failed', status='error', reason=str(exc), payload={'mode': 'macro'})
        print(f'[vector_scheduler] macro refresh failed: {exc}')
    finally:
        _end_run()


def start_daemon() -> None:
    ensure_runtime_dependencies(['apscheduler'])
    try:
        from apscheduler.schedulers.blocking import BlockingScheduler
    except ImportError:
        print('[vector_scheduler] apscheduler not installed. Cannot run daemon.')
        return

    scheduler = BlockingScheduler()
    scheduler.add_job(run_market_refresh, 'interval', minutes=PRICE_REFRESH_MINUTES, id='market_refresh', max_instances=1, coalesce=True, misfire_grace_time=900)
    scheduler.add_job(run_pipeline, 'interval', hours=SCHEDULE_INTERVAL_HOURS, id='full_pipeline_refresh', max_instances=1, coalesce=True, misfire_grace_time=1800)
    scheduler.add_job(run_macro_refresh, 'interval', hours=MACRO_REFRESH_HOURS, id='macro_refresh', max_instances=1, coalesce=True, misfire_grace_time=1800)

    print('[vector_scheduler] Smart refresh daemon started with:')
    print(f'  - market refresh every {PRICE_REFRESH_MINUTES} minutes')
    print(f'  - full pipeline refresh every {SCHEDULE_INTERVAL_HOURS} hours')
    print(f'  - macro refresh every {MACRO_REFRESH_HOURS} hours')
    print(f'  - forecast target cadence every {FORECAST_REFRESH_HOURS} hours (within market/full refresh)')
    print(f'  - fundamentals target cadence every {FUNDAMENTAL_REFRESH_HOURS} hours (within full refresh)')
    print('Press Ctrl+C to stop.')
    try:
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        print('\n[vector_scheduler] Daemon stopped.')


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--run-once':
        run_pipeline()
    else:
        run_pipeline()
        start_daemon()
