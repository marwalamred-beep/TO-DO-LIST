
import streamlit as st
from datetime import date, timedelta
from task_manager import (
    CATEGORIES, PRIORITIES, STATUSES, add_task, update_task, delete_task,
    load_tasks, filter_tasks, sort_tasks, get_stats, complete_task,
)

st.set_page_config(page_title="My Tasks", page_icon="✅", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"] { font-family: Inter, sans-serif; }
.stApp { background: #F0F7FF; color: #1E293B; }
.block-container { max-width: 1180px; padding-top: 2rem; padding-bottom: 3rem; }
.hero {
  background: linear-gradient(120deg,#2563EB,#1E40AF); color:white;
  padding:1.55rem 1.8rem; border-radius:22px; margin-bottom:1.2rem;
  box-shadow:0 12px 30px rgba(37,99,235,.17);
}
.hero h1 { color:white; font-size:2rem; font-weight:800; margin:0; }
.hero p { color:#DBEAFE; margin:.35rem 0 0; }
.stat {
  background:white; border:1px solid #DBEAFE; border-radius:18px;
  padding:1rem 1.1rem; box-shadow:0 5px 18px rgba(30,64,175,.045);
  min-height:112px;
}
.stat-label { color:#64748B; font-size:.88rem; font-weight:600; }
.stat-value { color:#1E293B; font-size:1.8rem; font-weight:800; margin-top:.25rem; }
.task-card {
  background:white; border:1px solid #DBEAFE; border-radius:17px;
  padding:1rem 1.15rem; margin:.55rem 0;
  box-shadow:0 4px 15px rgba(30,64,175,.045);
}
.task-title { color:#1E293B; font-weight:700; font-size:1.05rem; }
.task-desc { color:#64748B; font-size:.91rem; margin:.35rem 0 .65rem; }
.tag { display:inline-block; padding:.22rem .62rem; border-radius:999px;
  font-size:.76rem; font-weight:700; margin-right:.3rem; }
.high { color:#B91C1C; background:#FEE2E2; }
.medium { color:#C2410C; background:#FFEDD5; }
.low { color:#15803D; background:#DCFCE7; }
.meta { color:#64748B; font-size:.82rem; }
.stButton button { border-radius:11px; font-weight:600; }
div[data-testid="stForm"] { background:white; border:1px solid #DBEAFE;
  padding:1rem 1.2rem; border-radius:18px; }
</style>
""", unsafe_allow_html=True)

tasks = load_tasks()
stats = get_stats(tasks)
today = date.today()

st.markdown(f"""
<div class="hero">
  <h1>✅ My Tasks</h1>
  <p>Organize your day, achieve your goals. &nbsp;·&nbsp; {today.strftime('%A, %B %d, %Y')}</p>
</div>
""", unsafe_allow_html=True)

# Dashboard statistics
cols = st.columns(4)
stat_items = [
    ("Total tasks", stats["total"], "📋"),
    ("Completed", stats["completed"], "✅"),
    ("Pending", stats["pending"], "⏳"),
    ("In progress", stats["in_progress"], "🚀"),
]
for col, (label, value, emoji) in zip(cols, stat_items):
    with col:
        st.markdown(f'<div class="stat"><div class="stat-label">{emoji} {label}</div><div class="stat-value">{value}</div></div>', unsafe_allow_html=True)

progress = stats["progress"]
st.markdown(f"**Overall progress** · {progress:.0f}%")
st.progress(progress / 100 if stats["total"] else 0.0)
st.caption(f"{stats['completed']} of {stats['total']} tasks completed")

st.divider()
left, right = st.columns([1, 2.1], gap="large")

with left:
    st.subheader("＋ Add a task")
    with st.form("add_task_form", clear_on_submit=True):
        title = st.text_input("Task title *", placeholder="e.g. Study Python")
        description = st.text_area("Description", placeholder="Add a few details…", height=90)
        category = st.selectbox("Category", CATEGORIES)
        priority = st.selectbox("Priority", PRIORITIES, index=1)
        due_date = st.date_input("Due date", value=today)
        status = st.selectbox("Status", STATUSES)
        submitted = st.form_submit_button("Add task", type="primary", use_container_width=True)
        if submitted:
            if not title.strip():
                st.error("Please enter a task title.")
            else:
                add_task(title, description, category, priority, due_date.isoformat(), status)
                st.success("Task added successfully!")
                st.rerun()

    st.subheader("🔎 Find your tasks")
    view = st.selectbox("View", ["All Tasks", "Today's Tasks", "Upcoming Tasks", "Completed Tasks", "Pending Tasks"])
    search = st.text_input("Search by title", placeholder="Search…")
    category_filter = st.selectbox("Category", ["All"] + CATEGORIES)
    priority_filter = st.selectbox("Priority", ["All"] + PRIORITIES)
    status_filter = st.selectbox("Status", ["All"] + STATUSES)
    sort_by = st.selectbox("Sort by", ["Due date", "Priority", "Creation date"])
    if st.button("Reset filters", use_container_width=True):
        st.rerun()

with right:
    st.subheader("Your task list")
    visible_tasks = filter_tasks(
        tasks, view=view, search=search, category=category_filter,
        priority=priority_filter, status=status_filter, today=today.isoformat()
    )
    visible_tasks = sort_tasks(visible_tasks, sort_by)
    st.caption(f"{len(visible_tasks)} task(s) shown")

    if not visible_tasks:
        st.markdown("""
        <div class="task-card" style="text-align:center;padding:2.3rem 1rem">
          <div style="font-size:2rem">🌤️</div>
          <strong>Nothing to show here</strong>
          <p class="meta">Add a task or adjust your filters to get started.</p>
        </div>
        """, unsafe_allow_html=True)

    for task in visible_tasks:
        priority_class = task["priority"].lower()
        due = task.get("due_date") or "No due date"
        overdue = (
            task["status"] != "Completed" and task.get("due_date")
            and task["due_date"] < today.isoformat()
        )
        due_label = f"⚠️ Overdue · {due}" if overdue else f"📅 {due}"
        st.markdown(f"""
        <div class="task-card">
          <div class="task-title">{'✓ ' if task['status'] == 'Completed' else ''}{task['title']}</div>
          <div class="task-desc">{task.get('description') or 'No description provided.'}</div>
          <span class="tag {priority_class}">{task['priority']} priority</span>
          <span class="tag" style="background:#EFF6FF;color:#1D4ED8">{task['category']}</span>
          <span class="tag" style="background:#F1F5F9;color:#475569">{task['status']}</span>
          <div class="meta" style="margin-top:.6rem">{due_label} &nbsp;·&nbsp; Created {task.get('created_at','')}</div>
        </div>
        """, unsafe_allow_html=True)

        action_cols = st.columns([1, 1, 1, 2])
        with action_cols[0]:
            if task["status"] != "Completed":
                if st.button("✓ Complete", key=f"complete_{task['id']}"):
                    complete_task(task["id"])
                    st.success("Task completed!")
                    st.rerun()
        with action_cols[1]:
            if st.button("✏️ Edit", key=f"edit_{task['id']}"):
                st.session_state[f"editing_{task['id']}"] = not st.session_state.get(f"editing_{task['id']}", False)
        with action_cols[2]:
            if st.button("🗑️ Delete", key=f"delete_{task['id']}"):
                st.session_state[f"confirm_delete_{task['id']}"] = True

        if st.session_state.get(f"confirm_delete_{task['id']}", False):
            st.warning(f"Delete “{task['title']}”? This cannot be undone.")
            yes_col, no_col = st.columns(2)
            with yes_col:
                if st.button("Yes, delete", key=f"yes_delete_{task['id']}", type="primary"):
                    delete_task(task["id"])
                    st.session_state.pop(f"confirm_delete_{task['id']}", None)
                    st.success("Task deleted.")
                    st.rerun()
            with no_col:
                if st.button("Cancel", key=f"no_delete_{task['id']}"):
                    st.session_state.pop(f"confirm_delete_{task['id']}", None)
                    st.rerun()

        if st.session_state.get(f"editing_{task['id']}", False):
            with st.form(f"edit_form_{task['id']}"):
                st.markdown(f"**Edit: {task['title']}**")
                edit_title = st.text_input("Title", value=task["title"], key=f"title_{task['id']}")
                edit_description = st.text_area("Description", value=task.get("description", ""), key=f"desc_{task['id']}")
                edit_category = st.selectbox("Category", CATEGORIES, index=CATEGORIES.index(task["category"]), key=f"cat_{task['id']}")
                edit_priority = st.selectbox("Priority", PRIORITIES, index=PRIORITIES.index(task["priority"]), key=f"pri_{task['id']}")
                initial_due = date.fromisoformat(task["due_date"]) if task.get("due_date") else today
                edit_due = st.date_input("Due date", value=initial_due, key=f"due_{task['id']}")
                edit_status = st.selectbox("Status", STATUSES, index=STATUSES.index(task["status"]), key=f"status_{task['id']}")
                save_col, cancel_col = st.columns(2)
                with save_col:
                    save = st.form_submit_button("Save changes", type="primary", use_container_width=True)
                with cancel_col:
                    cancel = st.form_submit_button("Cancel", use_container_width=True)
                if save:
                    if not edit_title.strip():
                        st.error("Task title cannot be empty.")
                    else:
                        update_task(task["id"], {
                            "title": edit_title.strip(),
                            "description": edit_description.strip(),
                            "category": edit_category,
                            "priority": edit_priority,
                            "due_date": edit_due.isoformat(),
                            "status": edit_status,
                        })
                        st.success("Task updated.")
                        st.session_state[f"editing_{task['id']}"] = False
                        st.rerun()
                if cancel:
                    st.session_state[f"editing_{task['id']}"] = False
                    st.rerun()

st.markdown("<p style='text-align:center;color:#64748B;font-size:.8rem;margin-top:2rem'>My Tasks · Your day, organized.</p>", unsafe_allow_html=True)
