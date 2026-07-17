"""Streamlit フロントエンド。

タスク管理に加えて「タグ付け」と「作業時間の計測・可視化」を行う。
バックエンド API (FastAPI) を HTTP で呼び出す。

起動:
    streamlit run frontend/app.py
"""

import os
from datetime import UTC, datetime

import pandas as pd
import requests
import streamlit as st

API_BASE = os.environ.get("API_BASE", "http://127.0.0.1:8000")

st.set_page_config(page_title="Todo & Time Tracker", page_icon="⏱️", layout="wide")


# ----------------------------------------------------------------- API helpers
def api(method: str, path: str, **kwargs):
    res = requests.request(method, f"{API_BASE}{path}", timeout=10, **kwargs)
    res.raise_for_status()
    if res.status_code == 204 or not res.content:
        return None
    return res.json()


def get_tags() -> list[str]:
    try:
        return api("GET", "/tags")["tags"]
    except Exception:
        return [
            "コーディング",
            "文書作成",
            "企画",
            "ビジネス",
            "会議",
            "調査",
            "レビュー",
            "その他",
        ]


def fmt_duration(seconds: int | float) -> str:
    seconds = int(seconds)
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    if h:
        return f"{h}時間{m}分"
    if m:
        return f"{m}分{s}秒"
    return f"{s}秒"


def running_elapsed(started_at: str) -> int:
    started = datetime.fromisoformat(started_at)
    if started.tzinfo is None:
        started = started.replace(tzinfo=UTC)
    return int((datetime.now(UTC) - started).total_seconds())


# ----------------------------------------------------------------- Sidebar
page = st.sidebar.radio("ページ", ["タスク", "ダッシュボード"])

try:
    active = api("GET", "/active-timer")
except Exception:
    st.sidebar.error("バックエンドに接続できません。API を起動してください。")
    st.stop()

st.sidebar.divider()
if active:
    todo = api("GET", f"/todos/{active['todo_id']}")
    elapsed = running_elapsed(active["started_at"])
    st.sidebar.success(f"⏱️ 計測中: {todo['title']}\n\n経過 {fmt_duration(elapsed)}")
    if st.sidebar.button("⏹ 停止", use_container_width=True):
        api("POST", f"/todos/{active['todo_id']}/timer/stop")
        st.rerun()
else:
    st.sidebar.info("計測中のタスクはありません")


# ----------------------------------------------------------------- Task page
if page == "タスク":
    st.title("タスク")

    with st.expander("➕ 新規タスクを追加", expanded=False):
        with st.form("create", clear_on_submit=True):
            title = st.text_input("タスク名", max_chars=100)
            col1, col2, col3 = st.columns(3)
            tag = col1.selectbox("タグ", get_tags())
            priority = col2.number_input("優先度", min_value=0, value=0, step=1)
            deadline = col3.date_input("期日", value=None)
            if st.form_submit_button("追加") and title:
                payload = {"title": title, "tag": tag, "priority": int(priority)}
                if deadline:
                    payload["deadline"] = deadline.isoformat()
                api("POST", "/todos", json=payload)
                st.success("追加しました")
                st.rerun()

    show_done = st.toggle("完了タスクも表示", value=False)
    todos = api("GET", "/todos") if show_done else api("GET", "/todos", params={"completed": False})

    if not todos:
        st.info("タスクがありません。上から追加してください。")

    active_id = active["todo_id"] if active else None
    for todo in todos:
        with st.container(border=True):
            cols = st.columns([5, 2, 2, 2])
            deadline = f" ・期日 {todo['deadline']}" if todo.get("deadline") else ""
            done = "✅ " if todo["completed"] else ""
            meta = f"`{todo['tag']}` 優先度{todo['priority']}{deadline}"
            cols[0].markdown(f"**{done}{todo['title']}**  \n{meta}")

            if todo["id"] == active_id:
                if cols[1].button("⏹ 停止", key=f"stop{todo['id']}"):
                    api("POST", f"/todos/{todo['id']}/timer/stop")
                    st.rerun()
            else:
                if cols[1].button("▶ 計測開始", key=f"start{todo['id']}"):
                    api("POST", f"/todos/{todo['id']}/timer/start")
                    st.rerun()

            if not todo["completed"]:
                if cols[2].button("完了", key=f"done{todo['id']}"):
                    api("PATCH", f"/todos/{todo['id']}", json={"completed": True})
                    st.rerun()
            if cols[3].button("削除", key=f"del{todo['id']}"):
                api("DELETE", f"/todos/{todo['id']}")
                st.rerun()


# ----------------------------------------------------------------- Dashboard
elif page == "ダッシュボード":
    st.title("時間の使い方")
    st.caption("タグ別・タスク別に、これまでの累計作業時間を表示します（計測中の分も含む）。")

    by_tag = api("GET", "/stats/by-tag")
    by_task = api("GET", "/stats/by-task")

    total = sum(row["total_seconds"] for row in by_tag)
    st.metric("累計作業時間", fmt_duration(total))

    if not by_tag:
        st.info("まだ計測データがありません。タスクを計測すると集計が表示されます。")
    else:
        left, right = st.columns(2)

        with left:
            st.subheader("タグ別")
            df_tag = pd.DataFrame(by_tag)
            df_tag["時間(分)"] = (df_tag["total_seconds"] / 60).round(1)
            st.bar_chart(df_tag.set_index("tag")["時間(分)"])
            df_tag["合計"] = df_tag["total_seconds"].map(fmt_duration)
            st.dataframe(
                df_tag[["tag", "合計", "task_count"]].rename(
                    columns={"tag": "タグ", "task_count": "タスク数"}
                ),
                hide_index=True,
                use_container_width=True,
            )

        with right:
            st.subheader("タスク別 (上位)")
            df_task = pd.DataFrame(by_task).head(10)
            df_task["時間(分)"] = (df_task["total_seconds"] / 60).round(1)
            st.bar_chart(df_task.set_index("title")["時間(分)"])
            df_task["合計"] = df_task["total_seconds"].map(fmt_duration)
            st.dataframe(
                df_task[["title", "tag", "合計"]].rename(
                    columns={"title": "タスク", "tag": "タグ"}
                ),
                hide_index=True,
                use_container_width=True,
            )
