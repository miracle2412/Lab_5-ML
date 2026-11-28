
"""
Laboratory Work No. 5.2

Marketing Intelligence
Interactive marketing analytics workspace.

Powered by PostgreSQL, MCP, Ollama,
and Qwen 2.5 3B.
"""

import os
import asyncio
import json
import time

import httpx
import pandas as pd
import plotly.express as px
import streamlit as st

from agent import MarketingAgent

from mcp_client import (
    connect_to_server,
    discover_tools,
    execute_tool
)


# ==================================================
# 1. Application Configuration
# ==================================================

st.set_page_config(
    page_title="Marketing Intelligence",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

PRIMARY = "#6366F1"
POSITIVE = "#10B981"
SECONDARY = "#94A3B8"

MODEL = os.getenv(
    "LLM_MODEL",
    "qwen2.5:3b"
)

LLM_URL = os.getenv(
    "LLM_BASE_URL",
    "http://ollama:11434"
).rstrip("/")

CAMPAIGN_COLORS = {
    "No E-Mail": SECONDARY,
    "Mens E-Mail": PRIMARY,
    "Womens E-Mail": POSITIVE
}

agent = MarketingAgent()


# ==================================================
# 2. Custom Interface Styles
# ==================================================

st.markdown(
    """
    <style>
    /* Main workspace */
    .block-container {
        padding-top: 5rem !important;
        padding-bottom: 3rem;
        max-width: 1440px;
    }

    /* Sidebar: keep layout wrappers transparent */
    [data-testid="stSidebar"],
    [data-testid="stSidebarContent"] {
        background-color: #151B2D !important;
    }
    [data-testid="stSidebar"] [data-testid="stVerticalBlockBorderWrapper"] {
        background-color: transparent !important;
    }
    [data-testid="stSidebar"] h1,
    [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3,
    [data-testid="stSidebar"] p,
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] span {
        color: #E2E8F0;
    }
    [data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {
        color: #AAB6CA;
    }
    [data-testid="stSidebar"] hr {
        border-color: #354057;
    }
    [data-testid="stSidebar"] [role="radiogroup"] {
        gap: 4px;
    }
    [data-testid="stSidebar"] [role="radiogroup"] label {
        padding: 8px 12px;
        border-radius: 8px;
        box-sizing: border-box;
        width: 100%;
        min-height: 40px;
        transition: background-color 0.15s ease;
    }
    [data-testid="stSidebar"] [role="radiogroup"] label:hover {
        background-color: #293449;
    }
    [data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {
        background-color: #5558D9;
    }
    [data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) * {
        color: #FFFFFF !important;
    }
    [data-testid="stSidebar"] .stButton button {
        background-color: #293449 !important;
        border: 1px solid #475569 !important;
        color: #FFFFFF !important;
    }
    [data-testid="stSidebar"] .stButton button * {
        color: #FFFFFF !important;
    }
    [data-testid="stSidebar"] .stButton button:hover {
        background-color: #35435C !important;
        border-color: #818CF8 !important;
    }

    /* KPI cards only; do not color generic layout wrappers */
    [data-testid="stMetric"] {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 12px;
        padding: 18px 20px;
        min-height: 116px;
    }
    [data-testid="stMetricValue"] {
        font-weight: 700;
        color: #172033;
    }
    [data-testid="stMetricLabel"] {
        color: #64748B;
    }
    h1 { letter-spacing: -1.2px; }
    h2 { letter-spacing: -0.6px; }
    .eyebrow {
        color: #6366F1;
        font-size: 12px;
        font-weight: 700;
        letter-spacing: 1.5px;
        text-transform: uppercase;
        margin-bottom: 8px;
    }
    .page-description {
        color: #64748B;
        font-size: 15px;
        margin-bottom: 24px;
    }
    .assistant-banner {
        background: #EEF2FF;
        border: 1px solid #C7D2FE;
        border-radius: 14px;
        padding: 24px;
        margin: 12px 0;
    }
    .assistant-banner h3 { color: #312E81; margin-top: 0; }
    .assistant-banner p { color: #475569; margin-bottom: 0; }
    div.stButton > button {
        border-radius: 8px;
        font-weight: 600;
        min-height: 44px;
        transition: background-color 0.15s ease;
    }
    </style>
    """,
    unsafe_allow_html=True
)


# ==================================================
# 3. MCP Data Access
# ==================================================

async def call_mcp_async(name, arguments=None):

    result = None
    tool_error = None

    async with connect_to_server() as session:

        try:

            result = await execute_tool(
                session,
                name,
                arguments or {}
            )

        except RuntimeError as error:

            tool_error = error

    if tool_error is not None:
        raise tool_error

    return result


def call_mcp(name, arguments=None):

    return asyncio.run(
        call_mcp_async(name, arguments)
    )


@st.cache_data(ttl=60, show_spinner=False)
def load_overview():

    async def run():

        async with connect_to_server() as session:

            customers = await execute_tool(
                session,
                "search_customers",
                {"limit": 1}
            )

            campaigns = await execute_tool(
                session,
                "compare_campaigns",
                {"sort_by": "visit_rate_pct"}
            )

            tools = await discover_tools(session)

            return {
                "customer_count": customers["total_matches"],
                "campaigns": campaigns["campaigns"],
                "tools_count": len(tools),
                "best_campaign": campaigns["best_email_campaign"]
            }

    return asyncio.run(run())


def campaign_dataframe(items):

    rows = []

    for item in items:

        rows.append({
            "Campaign ID": item["campaign"]["campaign_id"],
            "Campaign": item["campaign"]["name"],
            "Control": item["campaign"]["is_control"],
            "Customers": item["customers"],
            "Website Visits": item["website_visits"],
            "Conversions": item["conversions"],
            "Visit Rate": item["visit_rate_pct"],
            "Conversion Rate": item["conversion_rate_pct"],
            "Revenue": item["total_revenue_usd"],
            "Average Spending": item["average_spending_usd"],
            "Visit Lift": item["visit_lift_pp"]
        })

    return pd.DataFrame(rows)


def customer_dataframe(customers):

    data = pd.DataFrame(customers)

    return data.rename(columns={
        "customer_id": "Customer ID",
        "recency": "Recency (months)",
        "history": "Historical Spending",
        "mens": "Men's Merchandise",
        "womens": "Women's Merchandise",
        "zip_code": "Geographic Segment",
        "newbie": "New Customer",
        "channel": "Channel"
    })


# ==================================================
# 4. Reusable UI Components
# ==================================================

def page_header(section, title, description):

    st.markdown(
        f'<div class="eyebrow">{section}</div>',
        unsafe_allow_html=True
    )

    st.title(title)

    st.markdown(
        f'<div class="page-description">{description}</div>',
        unsafe_allow_html=True
    )


def style_chart(fig):

    fig.update_layout(
        template="plotly_white",
        paper_bgcolor="white",
        plot_bgcolor="white",
        font={
            "family": "Arial",
            "color": "#334155",
            "size": 12
        },
        margin={
            "l": 20,
            "r": 20,
            "t": 35,
            "b": 30
        },
        height=340,
        showlegend=False
    )

    return fig



def campaign_chart(data, metric, suffix=""):

    chart_data = data.dropna(
        subset=[metric]
    )

    if metric in ["Revenue", "Average Spending"]:

        label_format = "$%{y:,.2f}"
        axis_prefix = "$"

    elif metric in ["Visit Rate", "Conversion Rate"]:

        label_format = "%{y:.2f}%"
        axis_prefix = ""

    elif metric == "Visit Lift":

        label_format = "%{y:.2f} pp"
        axis_prefix = ""

    else:

        label_format = "%{y:,.2f}"
        axis_prefix = ""

    fig = px.bar(
        chart_data,
        x="Campaign",
        y=metric,
        color="Campaign",
        color_discrete_map=CAMPAIGN_COLORS
    )

    fig.update_traces(
        texttemplate=label_format,
        textposition="outside",
        cliponaxis=False,
        marker_line_width=0,
        hovertemplate=(
            "%{x}<br>"
            + metric
            + ": "
            + label_format
            + "<extra></extra>"
        )
    )

    fig.update_yaxes(
        tickprefix=axis_prefix,
        ticksuffix=suffix,
        rangemode="tozero",
        gridcolor="#E2E8F0",
        title=None
    )

    fig.update_xaxes(
        title=None
    )

    fig.update_layout(
        bargap=0.32
    )

    return style_chart(fig)



def render_campaign_table(data):

    st.dataframe(
        data.drop(columns=["Control"]),
        hide_index=True,
        use_container_width=True,
        column_config={
            "Customers": st.column_config.NumberColumn(
                format="%d"
            ),
            "Visit Rate": st.column_config.NumberColumn(
                format="%.2f%%"
            ),
            "Conversion Rate": st.column_config.NumberColumn(
                format="%.2f%%"
            ),
            "Revenue": st.column_config.NumberColumn(
                format="$%.2f"
            ),
            "Average Spending": st.column_config.NumberColumn(
                format="$%.2f"
            ),
            "Visit Lift": st.column_config.NumberColumn(
                format="%.2f pp"
            )
        }
    )


# ==================================================
# 5. Overview Page
# ==================================================

def render_overview():

    page_header(
        "Analytics workspace",
        "Marketing Overview",
        "Explore customer behavior and campaign performance."
    )

    overview = load_overview()

    data = campaign_dataframe(
        overview["campaigns"]
    )

    total_observations = data["Customers"].sum()
    total_visits = data["Website Visits"].sum()
    total_conversions = data["Conversions"].sum()

    visit_rate = (
        total_visits / total_observations * 100
        if total_observations else 0
    )

    conversion_rate = (
        total_conversions / total_observations * 100
        if total_observations else 0
    )

    columns = st.columns(4)

    columns[0].metric(
        "Total Customers",
        f"{overview['customer_count']:,}"
    )

    columns[1].metric(
        "Marketing Campaigns",
        len(data)
    )

    columns[2].metric(
        "Website Visit Rate",
        f"{visit_rate:.2f}%"
    )

    columns[3].metric(
        "Purchase Conversion",
        f"{conversion_rate:.2f}%"
    )

    st.write("")

    left, right = st.columns(2)

    with left:

        with st.container(border=True):

            st.subheader("Website Visit Rate")

            st.plotly_chart(
                campaign_chart(
                    data,
                    "Visit Rate",
                    "%"
                ),
                use_container_width=True
            )

    with right:

        with st.container(border=True):

            st.subheader("Purchase Conversion")

            st.plotly_chart(
                campaign_chart(
                    data,
                    "Conversion Rate",
                    "%"
                ),
                use_container_width=True
            )

    left, right = st.columns(2)

    with left:

        with st.container(border=True):

            st.subheader("Campaign Revenue")

            st.plotly_chart(
                campaign_chart(
                    data,
                    "Revenue"
                ),
                use_container_width=True
            )

    with right:

        with st.container(border=True):

            st.subheader("Average Customer Spending")

            st.plotly_chart(
                campaign_chart(
                    data,
                    "Average Spending"
                ),
                use_container_width=True
            )

    st.subheader("Campaign Summary")

    render_campaign_table(data)

    st.markdown(
        """
        <div class="assistant-banner">
            <div class="eyebrow">
                Powered by Qwen and MCP
            </div>
            <h3>Turn your data into answers.</h3>
            <p>
                Ask the AI assistant about campaign results,
                customer segments, and marketing performance.
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )

    st.caption(
        "Rates are calculated from observed campaign outcomes. "
        "They do not represent individual causal uplift."
    )


# ==================================================
# 6. Campaign Analytics Page
# ==================================================

def render_campaigns():

    page_header(
        "Campaign intelligence",
        "Campaign Analytics",
        "Compare marketing outcomes and explore individual campaigns."
    )

    overview = load_overview()

    data = campaign_dataframe(
        overview["campaigns"]
    )

    metric = st.selectbox(
        "Performance metric",
        [
            "Visit Rate",
            "Conversion Rate",
            "Revenue",
            "Average Spending",
            "Visit Lift"
        ]
    )

    suffix = (
        "%"
        if metric in ["Visit Rate", "Conversion Rate"]
        else " pp" if metric == "Visit Lift"
        else ""
    )

    with st.container(border=True):

        st.plotly_chart(
            campaign_chart(data, metric, suffix),
            use_container_width=True
        )

    st.subheader("Campaign Comparison")

    render_campaign_table(data)

    st.divider()

    st.subheader("Individual Campaign")

    campaign_id = st.selectbox(
        "Select a campaign",
        options=data["Campaign ID"].tolist(),
        format_func=lambda value: data.loc[
            data["Campaign ID"] == value,
            "Campaign"
        ].iloc[0]
    )

    item = data.loc[
        data["Campaign ID"] == campaign_id
    ].iloc[0]

    columns = st.columns(4)

    columns[0].metric(
        "Customers",
        f"{item['Customers']:,}"
    )

    columns[1].metric(
        "Website Visits",
        f"{item['Website Visits']:,}"
    )

    columns[2].metric(
        "Conversions",
        f"{item['Conversions']:,}"
    )

    columns[3].metric(
        "Total Revenue",
        f"${item['Revenue']:,.2f}"
    )

    st.subheader("Audience Segments")

    group_by = st.selectbox(
        "Group customers by",
        ["channel", "zip_code", "newbie"],
        format_func=lambda value: {
            "channel": "Purchasing Channel",
            "zip_code": "Geographic Segment",
            "newbie": "New Customer Status"
        }[value]
    )

    segments = call_mcp(
        "get_top_segments",
        {
            "group_by": group_by,
            "campaign_id": int(campaign_id),
            "min_customers": 100
        }
    )

    if segments["segments"]:

        segment_data = pd.DataFrame(
            segments["segments"]
        )

        segment_data["segment"] = (
            segment_data["segment"].astype(str)
        )

        fig = px.bar(
            segment_data,
            x="segment",
            y="visit_rate_pct",
            color_discrete_sequence=[PRIMARY],
            text_auto=".2f"
        )

        fig.update_xaxes(title="Customer Segment")
        fig.update_yaxes(
            title="Visit Rate",
            ticksuffix="%"
        )

        st.plotly_chart(
            style_chart(fig),
            use_container_width=True
        )

        
        st.dataframe(
            segment_data.rename(columns={
                "segment": "Customer Segment",
                "observations": "Customers",
                "website_visits": "Website Visits",
                "conversions": "Conversions",
                "visit_rate_pct": "Visit Rate",
                "conversion_rate_pct": "Conversion Rate",
                "average_spending_usd": "Average Spending"
            }),
            hide_index=True,
            use_container_width=True,
            column_config={
                "Customers": st.column_config.NumberColumn(
                    format="%d"
                ),
                "Visit Rate": st.column_config.NumberColumn(
                    format="%.2f%%"
                ),
                "Conversion Rate": st.column_config.NumberColumn(
                    format="%.2f%%"
                ),
                "Average Spending": st.column_config.NumberColumn(
                    format="$%.2f"
                )
            }
        )


    else:

        st.info(
            "No segment contains enough observations."
        )


# ==================================================
# 7. Customer Explorer Page
# ==================================================

def render_customers():

    page_header(
        "Customer intelligence",
        "Customer Explorer",
        "Search customer records using historical purchase attributes."
    )

    with st.form("customer_filters"):

        first, second = st.columns(2)

        with first:

            min_history = st.number_input(
                "Minimum historical spending (USD)",
                min_value=0.0,
                value=500.0,
                step=50.0
            )

            channel = st.selectbox(
                "Purchasing channel",
                ["All", "Web", "Phone", "Multichannel"]
            )

        with second:

            zip_code = st.selectbox(
                "Geographic segment",
                ["All", "Urban", "Suburban", "Rural"]
            )

            newbie = st.selectbox(
                "Customer status",
                ["All", "New customers", "Existing customers"]
            )

        limit = st.slider(
            "Maximum returned records",
            min_value=5,
            max_value=100,
            value=20,
            step=5
        )

        submitted = st.form_submit_button(
            "Search Customers",
            type="primary",
            use_container_width=True
        )

    if submitted:

        arguments = {
            "min_history": min_history,
            "limit": limit
        }

        if channel != "All":
            arguments["channel"] = channel

        if zip_code != "All":
            arguments["zip_code"] = zip_code

        if newbie != "All":

            arguments["newbie"] = (
                newbie == "New customers"
            )

        with st.spinner("Searching PostgreSQL through MCP..."):

            st.session_state.customer_search = call_mcp(
                "search_customers",
                arguments
            )

    result = st.session_state.get("customer_search")

    if result is not None:

        left, right = st.columns(2)

        left.metric(
            "Matching Customers",
            f"{result['total_matches']:,}"
        )

        right.metric(
            "Displayed Records",
            result["returned_customers"]
        )

        if result["customers"]:

            data = customer_dataframe(
                result["customers"]
            )

            st.dataframe(
                data,
                hide_index=True,
                use_container_width=True,
                column_config={
                    "Historical Spending":
                        st.column_config.NumberColumn(
                            format="$%.2f"
                        )
                }
            )

            st.download_button(
                "Download Search Results",
                data.to_csv(index=False),
                file_name="customer_search.csv",
                mime="text/csv"
            )

        else:

            st.info("No matching customers found.")

    st.divider()

    st.subheader("Customer Details")

    customer_id = st.number_input(
        "Customer ID",
        min_value=1,
        value=1,
        step=1
    )

    if st.button("Get Customer Details"):

        details = call_mcp(
            "get_customer_details",
            {"customer_id": int(customer_id)}
        )

        st.session_state.customer_details = details

    details = st.session_state.get("customer_details")

    if details:

        if details["found"]:

            st.dataframe(
                customer_dataframe(
                    [details["customer"]]
                ),
                hide_index=True,
                use_container_width=True
            )

            st.subheader("Campaign History")

            if details["campaign_history"]:

                st.dataframe(
                    pd.DataFrame(
                        details["campaign_history"]
                    ),
                    hide_index=True,
                    use_container_width=True
                )

            else:

                st.info(
                    "This customer has no campaign outcomes."
                )

        else:

            st.warning("Customer not found.")

    st.caption(
        "Merchandise purchase flags describe purchasing "
        "history, not customer gender."
    )


# ==================================================
# 8. AI Assistant Page
# ==================================================

EXAMPLE_QUESTIONS = [
    "Which email campaign achieved the highest website visit rate?",
    "Get the statistics for campaign ID 2.",
    "Find three customers with at least $500 in historical spending using the Web channel.",
    "Compare customer response rates across purchasing channels."
]


def render_tool_trace(result):

    calls = result.get("tool_calls", [])

    if not calls:
        return

    with st.expander(
        f"MCP execution trace — {len(calls)} call(s)"
    ):

        for call in calls:

            st.markdown(
                f"**{call['tool']}**"
            )

            st.caption(
                f"Status: {call['status']} | "
                f"Execution: "
                f"{call.get('execution_time_seconds', 0):.4f} s"
            )

            st.write("Arguments")
            st.json(call["arguments"])

            st.write("Exact tool result")
            st.json(call["result"])

            st.divider()


def render_chat_message(message):

    with st.chat_message(message["role"]):

        st.markdown(message["content"])

        if message.get("result"):

            result = message["result"]

            elapsed = result.get(
                "execution_time_seconds"
            )

            if elapsed is not None:

                st.caption(
                    f"{MODEL} · {elapsed:.2f} seconds"
                )

            render_tool_trace(result)


def process_question(question):

    st.session_state.messages.append({
        "role": "user",
        "content": question
    })

    with st.spinner(
        "Analyzing your request with the local AI model..."
    ):

        try:

            result = asyncio.run(
                agent.run(question)
            )

        except Exception as error:

            result = {
                "status": "failed",
                "answer": (
                    "The assistant could not complete "
                    "the request."
                ),
                "tool_calls": []
            }

            st.error(str(error))

    st.session_state.messages.append({
        "role": "assistant",
        "content": result["answer"],
        "result": result
    })

    if result["status"] == "confirmation_required":

        st.session_state.pending_action = (
            result["pending_action"]
        )


def render_assistant():

    page_header(
        "AI-powered analytics",
        "AI Marketing Assistant",
        "Ask questions about your marketing database in natural language."
    )

    st.caption(
        f"Local model: {MODEL} | "
        "MCP-enabled | No external LLM API key required"
    )

    if "messages" not in st.session_state:

        st.session_state.messages = []

    if "pending_action" not in st.session_state:

        st.session_state.pending_action = None

    if st.button("Clear Conversation"):

        st.session_state.messages = []
        st.session_state.pending_action = None

        st.rerun()

    selected_question = None

    if not st.session_state.messages:

        st.markdown("#### Start exploring your data")

        columns = st.columns(2)

        for index, question in enumerate(
            EXAMPLE_QUESTIONS
        ):

            with columns[index % 2]:

                if st.button(
                    question,
                    key=f"example_{index}",
                    use_container_width=True
                ):

                    selected_question = question

    for message in st.session_state.messages:

        render_chat_message(message)

    pending = st.session_state.pending_action

    if pending is not None:

        with st.container(border=True):

            st.warning(
                "Database modification requires confirmation."
            )

            st.write(
                f"Requested operation: **{pending['tool']}**"
            )

            st.json(pending["arguments"])

            confirm_col, cancel_col = st.columns(2)

            confirm = confirm_col.button(
                "Confirm Operation",
                type="primary",
                use_container_width=True
            )

            cancel = cancel_col.button(
                "Cancel Operation",
                use_container_width=True
            )

            if confirm or cancel:

                try:

                    result = asyncio.run(
                        agent.execute_confirmed_action(
                            pending,
                            confirmed=confirm
                        )
                    )

                    content = (
                        "Operation result:\n\n"
                        "```json\n"
                        + json.dumps(
                            result,
                            indent=2
                        )
                        + "\n```"
                    )

                    if result["status"] == "executed":

                        load_overview.clear()

                except Exception as error:

                    content = (
                        f"Operation failed: {error}"
                    )

                st.session_state.messages.append({
                    "role": "assistant",
                    "content": content
                })

                st.session_state.pending_action = None

                st.rerun()

    question = st.chat_input(
        "Ask a marketing question...",
        disabled=(
            st.session_state.pending_action is not None
        )
    )

    question = question or selected_question

    if question:

        process_question(question)
        st.rerun()

    st.caption(
        "AI-generated explanations may contain errors. "
        "Expand the MCP execution trace to inspect exact "
        "database results. Each request is processed independently."
    )


# ==================================================
# 9. System Health Page
# ==================================================

def render_system_health():

    page_header(
        "Infrastructure",
        "System Health",
        "Inspect service availability and tool capabilities."
    )

    st.subheader("PostgreSQL and MCP")

    try:

        async def inspect_mcp():

            async with connect_to_server() as session:

                tools = await discover_tools(session)

                campaigns = await execute_tool(
                    session,
                    "list_campaigns"
                )

                return tools, campaigns

        start = time.perf_counter()

        tools, campaigns = asyncio.run(
            inspect_mcp()
        )

        elapsed = (
            time.perf_counter() - start
        ) * 1000

        columns = st.columns(3)

        columns[0].metric(
            "Database",
            "Connected"
        )

        columns[1].metric(
            "MCP Tools",
            len(tools)
        )

        columns[2].metric(
            "Health Check",
            f"{elapsed:.0f} ms"
        )

        st.success(
            "MCP discovery and database query completed."
        )

        with st.expander("Registered MCP Tools"):

            for tool in tools:

                st.markdown(
                    f"**{tool['name']}**"
                )

                st.write(tool["description"])

                st.json(tool["input_schema"])

    except Exception as error:

        st.error(f"MCP health check failed: {error}")

    st.divider()

    st.subheader("Local Language Model")

    try:

        with httpx.Client(timeout=10.0) as client:

            tags = client.get(
                f"{LLM_URL}/api/tags"
            )

            tags.raise_for_status()

            version = client.get(
                f"{LLM_URL}/api/version"
            )

            version.raise_for_status()

            active = client.get(
                f"{LLM_URL}/api/ps"
            )

            active.raise_for_status()

        names = [
            item["name"]
            for item in tags.json()["models"]
        ]

        columns = st.columns(3)

        columns[0].metric(
            "Ollama API",
            "Online"
        )

        columns[1].metric(
            "Installed Models",
            len(names)
        )

        columns[2].metric(
            "Runtime Version",
            version.json()["version"]
        )

        if MODEL in names:

            st.success(
                f"Required model installed: {MODEL}"
            )

        else:

            st.warning(
                f"Required model not found: {MODEL}"
            )

        st.write("Loaded Models")

        if active.json().get("models"):

            st.dataframe(
                pd.DataFrame(active.json()["models"]),
                use_container_width=True
            )

        else:

            st.info(
                "The language model is in standby mode. "
                "It will automatically load when an AI request is submitted."
            )

    except Exception as error:

        st.error(
            f"Ollama health check failed: {error}"
        )

    st.divider()

    st.subheader("Application Information")

    st.json({
        "application": "Marketing Intelligence",
        "version": "1.0.0",
        "runtime": "Streamlit",
        "database": "PostgreSQL",
        "tool_protocol": "MCP over stdio",
        "language_model": MODEL,
        "llm_runtime": "Ollama"
    })


# ==================================================
# 10. Navigation
# ==================================================

with st.sidebar:

    st.markdown("## Marketing Intelligence")

    st.caption("Analytics workspace")

    st.divider()

    page = st.radio(
        "Workspace",
        [
            "Overview",
            "Campaigns",
            "Customers",
            "AI Assistant",
            "System Health"
        ],
        label_visibility="collapsed"
    )

    st.divider()

    st.markdown("**Language Model**")
    st.caption(MODEL)

    st.markdown("**Data Source**")
    st.caption("Hillstrom Email Marketing")

    if st.button(
        "Refresh Dashboard Data",
        use_container_width=True
    ):

        load_overview.clear()
        st.rerun()

    st.divider()

    st.caption(
        "Laboratory Work No. 5.2"
    )

    st.caption(
        "Machine Learning & AI Systems"
    )


# ==================================================
# 11. Application Router
# ==================================================

PAGES = {
    "Overview": render_overview,
    "Campaigns": render_campaigns,
    "Customers": render_customers,
    "AI Assistant": render_assistant,
    "System Health": render_system_health
}

try:

    PAGES[page]()

except Exception as error:

    st.error(
        "The application could not load the requested page."
    )

    with st.expander("Technical Details"):

        st.code(str(error))
