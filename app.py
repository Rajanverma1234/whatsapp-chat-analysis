import re
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
import preprocessor, helper

st.set_page_config(page_title="WhatsApp Chat Analyzer", page_icon="💬", layout="wide")

ACCENT = "#0E9F6E"
# sequential scale built from the accent's alpha, so it reads on both light and dark themes
HEAT_SCALE = [[0, "rgba(14,159,110,0.04)"], [1, "rgba(14,159,110,1)"]]

st.markdown("""
<style>
    .block-container {padding-top: 2rem; padding-bottom: 3rem; max-width: 1300px;}

    .hero {
        background: linear-gradient(135deg, #075E54 0%, #0E9F6E 60%, #25D366 100%);
        border-radius: 20px; padding: 2rem 2.2rem; color: #fff; margin-bottom: 1.5rem;
        box-shadow: 0 10px 30px rgba(7, 94, 84, 0.25);
    }
    .hero h1 {color: #fff; font-size: 2.1rem; margin: 0 0 .3rem 0; padding: 0;}
    .hero p {color: rgba(255,255,255,.88); margin: 0; font-size: 1.02rem;}
    .hero .chips {margin-top: 1rem; display: flex; flex-wrap: wrap; gap: .5rem;}
    .hero .chip {
        background: rgba(255,255,255,.16); border: 1px solid rgba(255,255,255,.25);
        padding: .3rem .8rem; border-radius: 999px; font-size: .85rem;
    }

    .stat-card {
        border: 1px solid rgba(128,128,128,.2); border-radius: 16px; padding: 1.1rem 1.3rem;
        background: rgba(128,128,128,.04); height: 100%;
        transition: transform .15s ease, box-shadow .15s ease;
    }
    .stat-card:hover {transform: translateY(-2px); box-shadow: 0 8px 22px rgba(0,0,0,.08);}
    .stat-card .label {font-size: .85rem; opacity: .7; display: flex; align-items: center; gap: .4rem;}
    .stat-card .value {font-size: 2rem; font-weight: 700; margin-top: .2rem; line-height: 1.2;}
    .stat-card .sub {font-size: .8rem; opacity: .6; margin-top: .2rem;}

    .section-title {font-size: 1.15rem; font-weight: 600; margin: .4rem 0 .1rem 0;}
    .section-caption {font-size: .85rem; opacity: .65; margin-bottom: .4rem;}

    .step-card {
        border: 1px solid rgba(128,128,128,.2); border-radius: 16px; padding: 1.3rem;
        background: rgba(128,128,128,.04); height: 100%;
    }
    .step-card .num {
        width: 34px; height: 34px; border-radius: 50%; background: #0E9F6E; color: #fff;
        display: flex; align-items: center; justify-content: center; font-weight: 700; margin-bottom: .7rem;
    }
    .step-card h4 {margin: 0 0 .3rem 0; padding: 0;}
    .step-card p {margin: 0; opacity: .75; font-size: .92rem;}

    [data-testid="stSidebar"] .brand {display: flex; align-items: center; gap: .6rem; margin-bottom: .3rem;}
    [data-testid="stSidebar"] .brand .logo {
        width: 42px; height: 42px; border-radius: 12px; font-size: 1.4rem;
        background: linear-gradient(135deg, #075E54, #25D366);
        display: flex; align-items: center; justify-content: center;
    }
    [data-testid="stSidebar"] .brand .name {font-weight: 700; font-size: 1.15rem; line-height: 1.2;}

    .stTabs [data-baseweb="tab-list"] {gap: .4rem;}
    .stTabs [data-baseweb="tab"] {padding: .5rem 1rem; border-radius: 10px 10px 0 0;}
</style>
""", unsafe_allow_html=True)


@st.cache_data(show_spinner="Reading your chat...")
def load_chat(data):
    return preprocessor.preprocess(data)


def style_fig(fig, height=360):
    fig.update_layout(
        height=height,
        margin=dict(l=10, r=10, t=10, b=10),
        hoverlabel=dict(font_size=13),
        bargap=0.25,
        showlegend=False,
    )
    fig.update_xaxes(showgrid=False, title=None)
    fig.update_yaxes(gridcolor="rgba(128,128,128,0.15)", zeroline=False, title=None)
    return fig


def show(fig):
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})


def section(title, caption=None):
    st.markdown(f'<div class="section-title">{title}</div>', unsafe_allow_html=True)
    if caption:
        st.markdown(f'<div class="section-caption">{caption}</div>', unsafe_allow_html=True)


def stat_card(icon, label, value, sub=""):
    return f"""
    <div class="stat-card">
        <div class="label">{icon} {label}</div>
        <div class="value">{value:,}</div>
        <div class="sub">{sub}</div>
    </div>"""


def bar(x, y, labels, horizontal=False, height=360):
    fig = px.bar(x=y if horizontal else x, y=x if horizontal else y,
                 orientation="h" if horizontal else "v", labels=labels)
    fig.update_traces(marker_color=ACCENT, marker_line_width=0, marker_cornerradius=4)
    if horizontal:
        fig.update_yaxes(autorange="reversed", gridcolor="rgba(0,0,0,0)")
        fig.update_xaxes(showgrid=True, gridcolor="rgba(128,128,128,0.15)")
    return style_fig(fig, height)


# ---------------- Sidebar ----------------
with st.sidebar:
    st.markdown("""
    <div class="brand">
        <div class="logo">💬</div>
        <div class="name">WhatsApp Chat<br>Analyzer</div>
    </div>
    """, unsafe_allow_html=True)
    st.caption("Turn your exported chat into insights.")
    st.divider()

    uploaded_file = st.file_uploader("Upload chat export (.txt)", type=["txt"])

    with st.expander("How do I export a chat?"):
        st.markdown(
            "1. Open the chat in WhatsApp\n"
            "2. Tap **⋮ → More → Export chat** (Android) or the **contact name → Export Chat** (iPhone)\n"
            "3. Choose **Without media**\n"
            "4. Upload the `.txt` file here\n\n"
            "Both 12-hour and 24-hour time formats are supported."
        )

# ---------------- Landing ----------------
if uploaded_file is None:
    st.markdown("""
    <div class="hero">
        <h1>💬 WhatsApp Chat Analyzer</h1>
        <p>Discover who talks the most, when your group is most active, favourite words and emojis — all from a chat export.</p>
        <div class="chips">
            <span class="chip">📈 Timelines</span><span class="chip">🔥 Activity heatmap</span>
            <span class="chip">👥 Top members</span><span class="chip">☁️ Word cloud</span><span class="chip">😀 Emoji stats</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    c1, c2, c3 = st.columns(3)
    steps = [
        ("Export", "Open any chat in WhatsApp and export it <b>without media</b>."),
        ("Upload", "Drop the <code>.txt</code> file into the uploader in the sidebar."),
        ("Explore", "Pick the whole group or one member and browse the insights."),
    ]
    for col, (i, (title, text)) in zip((c1, c2, c3), enumerate(steps, 1)):
        col.markdown(f'<div class="step-card"><div class="num">{i}</div><h4>{title}</h4><p>{text}</p></div>',
                     unsafe_allow_html=True)

    st.write("")
    st.info("🔒 Your chat is processed locally in this app and is never stored.", icon=None)
    st.stop()

# ---------------- Analysis ----------------
data = uploaded_file.getvalue().decode("utf-8", errors="ignore")
try:
    df = load_chat(data)
except ValueError as e:
    st.error(str(e))
    st.stop()

user_list = sorted(u for u in df['user'].unique() if u != 'group_notification')
user_list.insert(0, "Overall")

with st.sidebar:
    selected_user = st.selectbox("Show analysis for", user_list)
    st.caption(f"{len(user_list) - 1} participants · {len(df):,} messages")

chat_name = re.sub(r'^WhatsApp Chat with\s*', '', uploaded_file.name.rsplit('.', 1)[0]).strip() or "Your chat"
user_df = df if selected_user == "Overall" else df[df['user'] == selected_user]
start, end = df['date'].min(), df['date'].max()
active_days = user_df['only_date'].nunique()

st.markdown(f"""
<div class="hero">
    <h1>{chat_name}</h1>
    <p>{"Overall group analysis" if selected_user == "Overall" else f"Analysis for <b>{selected_user}</b>"}</p>
    <div class="chips">
        <span class="chip">📅 {start:%d %b %Y} – {end:%d %b %Y}</span>
        <span class="chip">👥 {len(user_list) - 1} participants</span>
        <span class="chip">🗓️ {active_days:,} active days</span>
    </div>
</div>
""", unsafe_allow_html=True)

# Stats Area
num_messages, words, num_media_messages, num_links = helper.fetch_stats(selected_user, df)
per_day = num_messages / active_days if active_days else 0
cols = st.columns(4)
cards = [
    ("💬", "Total Messages", num_messages, f"≈ {per_day:,.1f} per active day"),
    ("📝", "Total Words", words, f"≈ {words / num_messages:,.1f} per message" if num_messages else ""),
    ("🖼️", "Media Shared", num_media_messages, "photos, videos, docs & stickers"),
    ("🔗", "Links Shared", num_links, "URLs found in messages"),
]
for col, card in zip(cols, cards):
    col.markdown(stat_card(*card), unsafe_allow_html=True)

st.write("")

tab_names = ["📈 Timeline", "🔥 Activity", "💭 Words", "😀 Emojis"]
if selected_user == "Overall":
    tab_names.insert(2, "👥 Members")
tabs = dict(zip(tab_names, st.tabs(tab_names)))

# ---- Timeline
with tabs["📈 Timeline"]:
    with st.container(border=True):
        section("Monthly timeline", "Messages sent each month")
        timeline = helper.monthly_timeline(selected_user, df)
        fig = px.line(timeline, x='time', y='message', markers=True,
                      labels={'time': 'Month', 'message': 'Messages'})
        fig.update_traces(line=dict(color=ACCENT, width=2), marker=dict(size=8, color=ACCENT))
        fig.update_layout(hovermode="x unified")
        show(style_fig(fig))

    with st.container(border=True):
        section("Daily timeline", "Messages sent each day")
        daily = helper.daily_timeline(selected_user, df)
        fig = px.area(daily, x='only_date', y='message', labels={'only_date': 'Date', 'message': 'Messages'})
        fig.update_traces(line=dict(color=ACCENT, width=2), fillcolor="rgba(14,159,110,0.15)")
        fig.update_layout(hovermode="x unified")
        show(style_fig(fig))

# ---- Activity
with tabs["🔥 Activity"]:
    c1, c2 = st.columns(2)
    with c1, st.container(border=True):
        busy_day = helper.week_activity_map(selected_user, df)
        section("Most busy day", f"Peak: <b>{busy_day.idxmax()}</b>")
        show(bar(busy_day.index, busy_day.values, {'x': 'Day', 'y': 'Messages'}, height=320))
    with c2, st.container(border=True):
        busy_month = helper.month_activity_map(selected_user, df)
        section("Most busy month", f"Peak: <b>{busy_month.idxmax()}</b>")
        show(bar([m[:3] for m in busy_month.index], busy_month.values, {'x': 'Month', 'y': 'Messages'}, height=320))

    with st.container(border=True):
        section("Weekly activity map", "When messages are sent, by day and hour")
        heat = helper.activity_heatmap(selected_user, df)
        fig = go.Figure(go.Heatmap(
            z=heat.values, x=heat.columns, y=heat.index, colorscale=HEAT_SCALE,
            xgap=2, ygap=2, colorbar=dict(title="Msgs", thickness=12),
            hovertemplate="%{y}, %{x} h<br><b>%{z:.0f}</b> messages<extra></extra>",
        ))
        fig = style_fig(fig, 380)
        fig.update_yaxes(autorange="reversed", gridcolor="rgba(0,0,0,0)")
        fig.update_xaxes(title="Hour of day", tickangle=-45)
        show(fig)

# ---- Members
if "👥 Members" in tabs:
    with tabs["👥 Members"]:
        x, new_df = helper.most_busy_users(df)
        c1, c2 = st.columns([3, 2])
        with c1, st.container(border=True):
            section("Most busy users", "Top 10 members by messages sent")
            show(bar(x.index, x.values, {'x': 'Messages', 'y': 'Member'}, horizontal=True, height=400))
        with c2, st.container(border=True):
            section("Share of messages")
            st.dataframe(
                new_df, hide_index=True, width="stretch", height=400,
                column_config={
                    "name": "Member",
                    "messages": st.column_config.NumberColumn("Messages", format="%d"),
                    "percent": st.column_config.ProgressColumn("Share", format="%.1f%%", min_value=0,
                                                               max_value=float(new_df['percent'].max() or 1)),
                },
            )

# ---- Words
with tabs["💭 Words"]:
    with st.container(border=True):
        section("Word cloud", "The bigger the word, the more often it's used")
        df_wc = helper.create_wordcloud(selected_user, df)
        if df_wc is None:
            st.info("Not enough text messages to build a word cloud.")
        else:
            st.image(df_wc.to_array(), width="stretch")

    with st.container(border=True):
        section("Most common words", "Top 20, excluding common Hinglish stop words")
        most_common_df = helper.most_common_words(selected_user, df)
        if most_common_df.empty:
            st.info("No words to show.")
        else:
            show(bar(most_common_df['word'], most_common_df['count'], {'x': 'Count', 'y': 'Word'},
                     horizontal=True, height=560))

# ---- Emojis
with tabs["😀 Emojis"]:
    emoji_df = helper.emoji_helper(selected_user, df)
    if emoji_df.empty:
        st.info("No emojis found in these messages. 🤷")
    else:
        c1, c2 = st.columns([3, 2])
        with c1, st.container(border=True):
            top = emoji_df.head(10)
            section("Top emojis", f"{emoji_df['count'].sum():,} emojis used · {len(emoji_df)} unique")
            fig = bar(top['emoji'], top['count'], {'x': 'Uses', 'y': 'Emoji'}, horizontal=True, height=420)
            fig.update_yaxes(tickfont=dict(size=22))
            show(fig)
        with c2, st.container(border=True):
            section("All emojis")
            st.dataframe(
                emoji_df, hide_index=True, width="stretch", height=420,
                column_config={"emoji": "Emoji", "count": st.column_config.NumberColumn("Uses", format="%d")},
            )
