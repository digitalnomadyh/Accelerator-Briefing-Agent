# main.py
# Accelerator Briefing Agent — Streamlit UI
# Run with: python -m streamlit run main.py

import os
import time
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")

from agent import generate_briefings, check_api_connection

# ─────────────────────────────────────────────
# DEMO DATA
# ─────────────────────────────────────────────
DEMO = {
    "org_name":            "Launchpad Asia",
    "programme_name":      "Spring 2026 Cohort",
    "programme_duration":  "24 weeks",
    "geographies":         "Singapore, London, Jakarta",
    "tools_used":          "Notion, Slack, Airtable",
    "delivery_model":      "Equity-free, 1:1 coaching, hybrid",
    "extra_notes":         "We support early-stage tech founders across Southeast Asia and the UK. Each founder receives a dedicated coach for the full programme duration.",
    "text_input_area": (
        "Week 14 progress update — Singapore Batch A, London Batch B, Jakarta Pilot.\n\n"
        "OVERALL STATUS\n"
        "Programme is on track overall. 38 of 44 active founders are progressing well toward "
        "Milestone 3. Two founders across cohorts have been escalated for urgent coach intervention. "
        "Mid-programme NPS for Batch A came in at 87 (target: 80) — strong signal on coaching quality.\n\n"
        "SINGAPORE BATCH A (20 founders)\n"
        "18 of 20 founders are on track for Milestone 3 completion by end of Week 15. "
        "2 founders (HealthTech, EdTech) flagged for coach intervention — both have delayed product "
        "validation due to regulatory blockers. Coaches have been briefed; escalation calls scheduled "
        "for Thursday. Coach utilisation rate this week: 94%. All 20 founders have completed the "
        "mid-programme reflection survey.\n\n"
        "LONDON BATCH B (24 founders)\n"
        "Batch B officially launched Monday — onboarding completed smoothly. 24 founders onboarded, "
        "3 coach assignments still pending (targeting completion by Thursday EOD). "
        "Two founders have flagged early concerns around workspace access in the London hub — "
        "Ops team is resolving. First group coaching session scheduled for Friday 10am GMT.\n\n"
        "JAKARTA PILOT (8 founders — paused)\n"
        "Jakarta pilot delayed by 2 weeks due to visa complications for 2 international coaches. "
        "Local backup coaches have been identified and fully briefed. Revised start date: 2 June. "
        "All 8 founders have been notified and have confirmed continued commitment.\n\n"
        "PLATFORM & TOOLS\n"
        "Platform v2 rollout is scheduled for next Tuesday. All 31 active coaches must complete "
        "the 30-min onboarding session by Monday EOD — 18 of 31 done so far. "
        "Notion workspace templates updated for Batch B. Airtable tracking board refreshed.\n\n"
        "FINANCIALS & APPROVALS NEEDED\n"
        "Budget extension request for Jakarta travel costs (est. £4,200) is pending Ops Lead sign-off "
        "by Friday — delay risks a gap in contractor availability for the revised June start. "
        "Q2 coach stipend payments processed on time for all Singapore coaches.\n\n"
        "NEXT WEEK PRIORITIES\n"
        "1. Finalise 3 pending London coach assignments by Thursday.\n"
        "2. Complete Platform v2 coach onboarding by Monday EOD.\n"
        "3. Ops Lead to approve Jakarta budget extension by Friday.\n"
        "4. Schedule Milestone 3 review panels for Singapore Batch A (Week 15).\n"
        "5. Prepare mid-programme report for Leadership Team — due Week 15 Friday."
    ),
}
from memory import save_update, get_update_count, get_all_counts, clear_audience_memory
from personas import PERSONAS
from voice_input import transcribe_audio, save_uploaded_file, cleanup_temp_file, SUPPORTED_FORMATS

# ─────────────────────────────────────────────
# PAGE CONFIG
# ─────────────────────────────────────────────
st.set_page_config(
    page_title="Accelerator Briefing Agent",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────────
# CUSTOM STYLES
# ─────────────────────────────────────────────
st.markdown("""
<style>
    .main-header {
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
        padding: 2rem 2rem 1.5rem;
        border-radius: 12px;
        margin-bottom: 1.5rem;
        color: white;
    }
    .memory-badge {
        background: #e3f2fd;
        color: #1565c0;
        padding: 2px 8px;
        border-radius: 12px;
        font-size: 0.75rem;
        font-weight: 600;
    }
    div[data-testid="stExpander"] {
        border: 1px solid #e0e0e0;
        border-radius: 8px;
        margin-bottom: 0.75rem;
    }
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────
# SIDEBAR
# ─────────────────────────────────────────────
# ─────────────────────────────────────────────
# SESSION STATE DEFAULTS
# ─────────────────────────────────────────────
for field in ["org_name", "programme_name", "programme_duration",
              "geographies", "tools_used", "delivery_model",
              "extra_notes", "text_input_area"]:
    if field not in st.session_state:
        st.session_state[field] = ""

# ─────────────────────────────────────────────
# SIDEBAR
# ─────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 🚀 Accelerator\nBriefing Agent")
    st.caption("One update · Five tailored communications")
    st.divider()

    # ── Load Demo button ──
    if st.button("🎬 Load Demo Data", use_container_width=True, type="secondary"):
        for k, v in DEMO.items():
            st.session_state[k] = v
        st.toast("Demo data loaded! Hit Generate to see it in action.", icon="🎬")
        st.rerun()

    st.divider()

    # ── API Key ──
    st.markdown("### 🔑 API Key")
    api_key_input = st.text_input(
        "Groq API Key",
        type="password",
        placeholder="gsk_...",
        value=os.getenv("GROQ_API_KEY", ""),
        help="Free key at console.groq.com",
    )
    if api_key_input:
        os.environ["GROQ_API_KEY"] = api_key_input
    st.caption("Get a free key at [console.groq.com](https://console.groq.com)")
    if st.button("Test Connection", use_container_width=True):
        if not os.getenv("GROQ_API_KEY"):
            st.error("❌ Enter your API key above first.")
        else:
            with st.spinner("Checking..."):
                ok, msg = check_api_connection()
            if ok:
                st.success(f"✅ {msg}")
            else:
                st.error(f"❌ {msg}")

    st.divider()

    # ── Organisation Setup ──
    st.markdown("### 🏢 Your Organisation")
    st.caption("Optional — helps personalise generated briefings.")

    org_name          = st.text_input("Organisation name",  placeholder="e.g. Launchpad Accelerator",       key="org_name")
    programme_name    = st.text_input("Programme name",      placeholder="e.g. Spring 2026 Cohort",          key="programme_name")
    programme_duration= st.text_input("Programme duration",  placeholder="e.g. 24 weeks",                    key="programme_duration")
    geographies       = st.text_input("Geographies",         placeholder="e.g. Singapore, UK, Indonesia",    key="geographies")
    tools_used        = st.text_input("Tools used",          placeholder="e.g. Notion, Slack, Airtable",     key="tools_used")
    delivery_model    = st.text_input("Delivery model",      placeholder="e.g. equity-free, 1:1 coaching",   key="delivery_model")
    extra_notes       = st.text_area( "Anything else to know", placeholder="e.g. We serve EdTech founders at seed stage.", height=80, key="extra_notes")

    # Build org_context dict — only pass fields that are filled in
    org_context = {
        k: v for k, v in {
            "name": org_name,
            "programme": programme_name,
            "duration": programme_duration,
            "geographies": geographies,
            "tools": tools_used,
            "model": delivery_model,
            "notes": extra_notes,
        }.items() if v.strip()
    } or None

    st.divider()

    # ── Memory Bank ──
    st.markdown("### 🧠 Memory Bank")
    counts = get_all_counts()
    if counts:
        for audience_name, persona in PERSONAS.items():
            count = counts.get(audience_name, 0)
            if count > 0:
                col1, col2 = st.columns([3, 1])
                with col1:
                    st.caption(f"{persona['icon']} {audience_name.split('(')[0].strip()}")
                with col2:
                    st.markdown(
                        f'<span class="memory-badge">{count}</span>',
                        unsafe_allow_html=True,
                    )
        st.divider()
        if st.button("🗑️ Clear All Memory", use_container_width=True, type="secondary"):
            for name in PERSONAS:
                clear_audience_memory(name)
            st.success("Memory cleared!")
            st.rerun()
    else:
        st.caption("No updates saved yet.\nSave drafts to build continuity.")

    st.divider()

    # ── About ──
    with st.expander("ℹ️ About"):
        st.markdown("""
**How it works:**
1. Fill in your organisation details (optional but recommended)
2. Enter your raw update — text or voice memo
3. Agent generates 5 tailored drafts in parallel
4. Edit any draft, then save to memory
5. Future generations use saved history for continuity

**5 Audiences:**
- 🏛️ Leadership Team
- 📋 Operation Team Lead
- 🤝 Programme Manager Peers
- 🎯 Coach Network
- 🚀 Startup Founders (Cohort)

**Model:** llama-3.3-70b (via Groq ⚡)
        """)

# ─────────────────────────────────────────────
# MAIN HEADER
# ─────────────────────────────────────────────
header_org = f" · {org_name}" if org_name else ""
st.markdown(f"""
<div class="main-header">
    <h2 style="margin:0; color:white;">🚀 Accelerator Briefing Agent{header_org}</h2>
    <p style="margin:0.5rem 0 0; opacity:0.8; font-size:0.95rem;">
        One update &rarr; 5 tailored communications &nbsp;·&nbsp;
        Leadership &nbsp;·&nbsp; Ops Lead &nbsp;·&nbsp; PM Peers &nbsp;·&nbsp;
        Coaches &nbsp;·&nbsp; Founders
    </p>
</div>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────
# INPUT SECTION
# ─────────────────────────────────────────────
st.markdown("### 📥 Your Raw Update")

input_tab, voice_tab = st.tabs(["📝 Text Input", "🎙️ Voice Memo"])

raw_update = ""

with input_tab:
    text_input = st.text_area(
        "Paste your raw notes, brain-dump, or status update:",
        height=300,
        placeholder=(
            "Example:\n"
            "Sprint 14 done. Cohort batch 3 kicked off — 28 founders onboarded, "
            "2 dropped out early. Batch 2 running smoothly, all coaches assigned. "
            "New geography launch delayed by 3 weeks — venue issue, working on fix. "
            "Methodology v2 rollout scheduled for next Monday. "
            "Need sign-off from Ops Lead on extended deadline for 4 founders."
        ),
        key="text_input_area",
    )
    raw_update = text_input

with voice_tab:
    st.markdown(
        f"Upload a voice memo and the agent will transcribe it. "
        f"Supported formats: `{'  ·  '.join(SUPPORTED_FORMATS)}`"
    )
    uploaded_audio = st.file_uploader(
        "Upload voice memo",
        type=[fmt.lstrip(".") for fmt in SUPPORTED_FORMATS],
        label_visibility="collapsed",
    )

    if uploaded_audio:
        col_btn, col_status = st.columns([2, 3])
        with col_btn:
            transcribe_btn = st.button(
                "🔄 Transcribe", type="primary", use_container_width=True
            )

        if transcribe_btn:
            with st.spinner(
                f"Transcribing '{uploaded_audio.name}'... "
                "(first run downloads ~150 MB model)"
            ):
                tmp_path = None
                try:
                    tmp_path = save_uploaded_file(uploaded_audio)
                    transcript = transcribe_audio(tmp_path)
                    st.session_state["transcript"] = transcript
                    st.success("✅ Transcription complete!")
                except Exception as e:
                    st.error(f"Transcription failed: {e}")
                    st.info(
                        "💡 Tip: Make sure faster-whisper is installed "
                        "(`pip install faster-whisper`), or use the Text Input tab."
                    )
                finally:
                    if tmp_path:
                        cleanup_temp_file(tmp_path)

        if "transcript" in st.session_state and st.session_state["transcript"]:
            st.markdown("**Transcription** (edit if needed before generating):")
            transcript_edit = st.text_area(
                "Transcription",
                value=st.session_state["transcript"],
                height=150,
                label_visibility="collapsed",
                key="transcript_edit",
            )
            raw_update = transcript_edit

# ─────────────────────────────────────────────
# GENERATE BUTTON
# ─────────────────────────────────────────────
st.markdown("---")
col_gen, col_hint = st.columns([2, 4])
with col_gen:
    generate_btn = st.button(
        "✨ Generate All 5 Briefings",
        type="primary",
        use_container_width=True,
        disabled=not bool(raw_update.strip()),
    )
with col_hint:
    if not raw_update.strip():
        st.caption("⬆️ Enter your update above to enable generation")
    else:
        word_count = len(raw_update.split())
        org_hint = f" · Using context for **{org_name}**" if org_name else " · No org context set (optional)"
        st.caption(f"📄 {word_count} words{org_hint}")

# ─────────────────────────────────────────────
# GENERATION & OUTPUT
# ─────────────────────────────────────────────
if generate_btn and raw_update.strip():
    if not os.getenv("GROQ_API_KEY"):
        st.error("❌ No API key found. Enter your Groq API key in the sidebar. Free at console.groq.com")
    else:
        progress_bar = st.progress(0, text="Starting generation...")
        status_placeholder = st.empty()

        with st.spinner(""):
            start_time = time.time()
            try:
                briefings = generate_briefings(raw_update, org_context=org_context)
                elapsed = time.time() - start_time
                progress_bar.progress(100, text=f"Done in {elapsed:.1f}s")
                status_placeholder.success(
                    f"✅ Generated {len(briefings)} briefings in {elapsed:.1f} seconds"
                )
                st.session_state["briefings"] = briefings
                st.session_state["raw_update_used"] = raw_update
            except ValueError as e:
                progress_bar.empty()
                st.error(f"❌ {e}")
            except Exception as e:
                progress_bar.empty()
                st.error(f"❌ Unexpected error: {e}")

# ─────────────────────────────────────────────
# DISPLAY BRIEFINGS
# ─────────────────────────────────────────────
if "briefings" in st.session_state and st.session_state["briefings"]:
    briefings = st.session_state["briefings"]
    raw_used = st.session_state.get("raw_update_used", "")

    st.markdown("### 📤 Generated Briefings")
    st.caption(
        "Review and edit each draft below. "
        "Click **Save to Memory** to store the final version — "
        "future generations will use it for narrative continuity."
    )

    for audience_name, persona in PERSONAS.items():
        draft = briefings.get(audience_name, "")
        if not draft:
            continue

        mem_count = get_update_count(audience_name)
        mem_label = f"{mem_count} saved" if mem_count > 0 else "no history yet"

        with st.expander(
            f"{persona['icon']} **{audience_name}** — _{persona['description']}_"
            f"  •  🧠 {mem_label}",
            expanded=True,
        ):
            edited_draft = st.text_area(
                "Edit draft:",
                value=draft,
                height=220,
                key=f"draft_{audience_name}",
                label_visibility="collapsed",
            )

            col_copy, col_save, col_spacer = st.columns([2, 2, 4])

            with col_copy:
                if st.button(
                    "📋 Copy", key=f"copy_{audience_name}", use_container_width=True
                ):
                    escaped = (
                        edited_draft.replace("\\", "\\\\")
                        .replace("`", "\\`")
                        .replace("$", "\\$")
                    )
                    st.markdown(
                        f"""<script>
                        navigator.clipboard.writeText(`{escaped}`)
                            .catch(err => console.error(err));
                        </script>""",
                        unsafe_allow_html=True,
                    )
                    st.toast(f"Copied {audience_name} draft!", icon="📋")

            with col_save:
                if st.button(
                    "💾 Save to Memory",
                    key=f"save_{audience_name}",
                    use_container_width=True,
                ):
                    save_update(audience_name, raw_used, edited_draft)
                    new_count = get_update_count(audience_name)
                    st.toast(
                        f"Saved! {audience_name} now has {new_count} update(s) in memory.",
                        icon="💾",
                    )
                    st.rerun()

    # ── Bulk save ──
    st.divider()
    col_bulk, col_info = st.columns([2, 5])
    with col_bulk:
        if st.button("💾 Save All 5 to Memory", use_container_width=True, type="secondary"):
            saved = 0
            for audience_name in PERSONAS:
                draft_key = f"draft_{audience_name}"
                draft_text = st.session_state.get(
                    draft_key, briefings.get(audience_name, "")
                )
                if draft_text:
                    save_update(audience_name, raw_used, draft_text)
                    saved += 1
            st.success(
                f"✅ Saved {saved} briefings to memory. "
                "Future generations will use these for narrative continuity."
            )
            st.rerun()
    with col_info:
        st.caption(
            "Saving builds the agent's memory — each saved draft helps maintain "
            "narrative continuity in your next update."
        )

# ─────────────────────────────────────────────
# EMPTY STATE
# ─────────────────────────────────────────────
else:
    if not raw_update.strip():
        st.markdown("""
<div style="text-align:center; padding: 3rem; color: #888; background: #fafafa;
     border: 2px dashed #ddd; border-radius: 12px; margin-top: 1rem;">
    <div style="font-size: 3rem">✍️</div>
    <h4 style="margin: 0.5rem 0; color: #555;">Enter your update to get started</h4>
    <p style="margin:0; font-size: 0.9rem">
        Type your raw notes above or upload a voice memo — your agent handles the rest.
    </p>
</div>
        """, unsafe_allow_html=True)
