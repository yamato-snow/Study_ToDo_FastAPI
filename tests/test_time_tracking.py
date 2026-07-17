"""時間計測ロジックの決定的ユニットテスト。

freezegun で時刻を固定し、「N 秒計測したら duration が正確に N 秒になる」ことや
稼働中の経過秒・複数セッションの合算・状態遷移を検証する。
crud 層を直接呼び出す（HTTP を介さない）。
"""

from freezegun import freeze_time

from backend import crud, schemas


def _make(db, tag="コーディング", title="実装"):
    return crud.create_todo(db, schemas.TodoCreate(title=title, tag=tag))


def test_duration_is_exact(db_session):
    with freeze_time("2026-01-01 10:00:00") as frozen:
        todo = _make(db_session)
        crud.start_timer(db_session, todo)
        frozen.move_to("2026-01-01 11:00:00")  # 1 時間経過
        entry = crud.stop_timer(db_session, todo)
    assert entry.duration_seconds == 3600


def test_multiple_sessions_are_summed(db_session):
    with freeze_time("2026-01-01 10:00:00") as frozen:
        todo = _make(db_session)
        crud.start_timer(db_session, todo)
        frozen.move_to("2026-01-01 10:30:00")  # 30 分
        crud.stop_timer(db_session, todo)

        frozen.move_to("2026-01-01 11:00:00")
        crud.start_timer(db_session, todo)
        frozen.move_to("2026-01-01 11:15:00")  # 15 分
        crud.stop_timer(db_session, todo)

        stats = crud.stats_by_task(db_session)
    assert stats[0].total_seconds == 30 * 60 + 15 * 60


def test_running_timer_counts_toward_stats(db_session):
    """停止していなくても、現在までの経過が集計に反映される。"""
    with freeze_time("2026-01-01 10:00:00") as frozen:
        todo = _make(db_session)
        crud.start_timer(db_session, todo)
        frozen.move_to("2026-01-01 10:10:00")  # 稼働中のまま 10 分
        by_tag = crud.stats_by_tag(db_session)
    assert by_tag[0].total_seconds == 600


def test_starting_new_timer_finalizes_previous_duration(db_session):
    """別タスクの計測を始めると、前タスクの稼働分が確定する。"""
    with freeze_time("2026-01-01 10:00:00") as frozen:
        a = _make(db_session, title="A")
        b = _make(db_session, title="B")
        crud.start_timer(db_session, a)
        frozen.move_to("2026-01-01 10:20:00")
        crud.start_timer(db_session, b)  # A は自動確定（20 分）
        stats = {s.title: s.total_seconds for s in crud.stats_by_task(db_session)}
    assert stats["A"] == 20 * 60


def test_restart_after_stop_creates_new_session(db_session):
    with freeze_time("2026-01-01 10:00:00") as frozen:
        todo = _make(db_session)
        crud.start_timer(db_session, todo)
        frozen.move_to("2026-01-01 10:05:00")
        crud.stop_timer(db_session, todo)
        frozen.move_to("2026-01-01 10:10:00")
        entry2 = crud.start_timer(db_session, todo)

    assert entry2.is_running
    db_session.refresh(todo)
    assert len(todo.time_entries) == 2  # 2 セッション記録される


def test_only_one_timer_runs_at_a_time(db_session):
    with freeze_time("2026-01-01 10:00:00"):
        a = _make(db_session, title="A")
        b = _make(db_session, title="B")
        crud.start_timer(db_session, a)
        crud.start_timer(db_session, b)
        assert crud.active_timer(db_session).todo_id == b.id
        # 稼働中は 1 件のみ
        assert crud.stop_timer(db_session, a) is None
