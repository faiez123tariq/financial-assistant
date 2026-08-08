import asyncio
import gradio as gr
import plotly.graph_objects as go

from financial_assistant.agent import chat


# ============================================================
# CONFIG
# ============================================================

HOST = "127.0.0.1"
PORT = 7860


# ============================================================
# COLORS
# Beige + White + Brown
# ============================================================

BG = "#F6EFE6"
CARD = "#FFFDF9"
WHITE = "#FFFFFF"

BROWN = "#6B4A32"
DARK_BROWN = "#3B2A1E"
LIGHT_BROWN = "#8A7361"

BEIGE = "#EAD9C4"
LIGHT_BEIGE = "#F3E8D8"

BORDER = "#E3D3BF"
ACCENT = "#B98D5E"


# ============================================================
# EMPTY CHART
# ============================================================

def empty_chart():

    fig = go.Figure()

    fig.update_layout(
        paper_bgcolor=CARD,
        plot_bgcolor=CARD,

        height=380,

        margin=dict(
            l=20,
            r=20,
            t=20,
            b=20,
        ),

        xaxis=dict(
            visible=False,
        ),

        yaxis=dict(
            visible=False,
        ),

        annotations=[
            dict(
                text="Ask about a stock to view market data",
                x=0.5,
                y=0.5,
                xref="paper",
                yref="paper",
                showarrow=False,
                font=dict(
                    size=15,
                    color=LIGHT_BROWN,
                ),
            )
        ],
    )

    return fig


# ============================================================
# CREATE STOCK CHART
# ============================================================

def make_chart(stock_data):

    if not stock_data:
        return empty_chart()

    if not isinstance(stock_data, dict):
        return empty_chart()

    if not stock_data.get("success"):
        return empty_chart()

    data = stock_data.get("data")

    if not isinstance(data, list):
        return empty_chart()

    if len(data) == 0:
        return empty_chart()

    dates = []
    prices = []

    for row in data:

        if not isinstance(row, dict):
            continue

        date = row.get("date")
        close = row.get("close")

        if date is None or close is None:
            continue

        try:
            close = float(close)
        except (TypeError, ValueError):
            continue

        dates.append(date)
        prices.append(close)

    if not dates:
        return empty_chart()

    fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=dates,
            y=prices,

            mode="lines",

            line=dict(
                color=BROWN,
                width=3,
            ),

            fill="tozeroy",

            fillcolor="rgba(107,74,50,0.08)",

            hovertemplate=(
                "<b>%{x}</b><br>"
                "Price: $%{y:.2f}"
                "<extra></extra>"
            ),
        )
    )

    fig.update_layout(
        paper_bgcolor=CARD,
        plot_bgcolor=CARD,

        height=380,

        margin=dict(
            l=20,
            r=20,
            t=25,
            b=20,
        ),

        xaxis=dict(
            showgrid=False,
            color=LIGHT_BROWN,
        ),

        yaxis=dict(
            showgrid=True,
            gridcolor="#EEE2D2",
            color=LIGHT_BROWN,
            tickprefix="$",
        ),

        hovermode="x unified",

        font=dict(
            color=DARK_BROWN,
        ),
    )

    return fig


# ============================================================
# STOCK INFORMATION CARD
# ============================================================

def make_stock_card(stock_data):

    if not stock_data:

        return """
        <div class="empty-market-card">

            <div class="market-icon">
                ◇
            </div>

            <div class="market-title">
                Market Overview
            </div>

            <div class="market-description">
                Ask me about a stock and I'll show you
                the latest available market information.
            </div>

        </div>
        """

    if not isinstance(stock_data, dict):

        return """
        <div class="empty-market-card">
            <div class="market-title">
                Market data unavailable
            </div>
        </div>
        """

    if not stock_data.get("success"):

        error = stock_data.get(
            "error",
            "Unable to retrieve market data."
        )

        return f"""
        <div class="empty-market-card">

            <div class="market-title">
                Market data unavailable
            </div>

            <div class="market-description">
                {error}
            </div>

        </div>
        """

    symbol = stock_data.get(
        "symbol",
        "—"
    )

    price = stock_data.get(
        "price"
    )

    currency = stock_data.get(
        "currency"
    ) or "USD"

    exchange = stock_data.get(
        "exchange"
    ) or "Market"

    # Price formatting

    if price is None:

        price_display = "—"

    else:

        try:
            price_display = f"{float(price):,.2f}"

        except (TypeError, ValueError):

            price_display = str(price)

    return f"""
    <div class="stock-card">

        <div class="stock-card-top">

            <div>

                <div class="stock-label">
                    LATEST MARKET PRICE
                </div>

                <div class="stock-symbol">
                    {symbol}
                </div>

            </div>

            <div class="exchange-badge">
                {exchange}
            </div>

        </div>


        <div class="stock-price">
            {price_display}

            <span>
                {currency}
            </span>
        </div>


        <div class="stock-source">
            Live market data via EODHD
        </div>

    </div>
    """


# ============================================================
# CONVERT GRADIO HISTORY TO CLAUDE HISTORY
# ============================================================

def convert_history(history):

    conversation = []

    if not history:
        return conversation

    for item in history:

        # Gradio 6 messages format
        #
        # {
        #     "role": "user",
        #     "content": "Hello"
        # }

        if not isinstance(item, dict):
            continue

        role = item.get("role")
        content = item.get("content")

        if not role:
            continue

        if content is None:
            continue

        # We only want text messages for Claude
        if not isinstance(content, str):
            continue

        conversation.append(
            {
                "role": role,
                "content": content,
            }
        )

    return conversation


# ============================================================
# MAIN CHAT FUNCTION
# ============================================================

def process_message(
    message,
    history,
):

    # Always make sure history is a list

    if history is None:
        history = []

    # Empty message

    if not message or not message.strip():

        return (
            history,
            "",
            empty_chart(),
            make_stock_card(None),
        )

    message = message.strip()

    try:

        # ====================================================
        # CONVERT PREVIOUS CHAT
        # ====================================================

        conversation = convert_history(
            history
        )

        # ====================================================
        # CALL OUR AI AGENT
        # ====================================================

        result = asyncio.run(
            chat(
                user_message=message,
                conversation=conversation,
            )
        )

        # ====================================================
        # PROCESS RESULT
        # ====================================================

        if isinstance(result, dict):

            answer = result.get(
                "answer",
                "I couldn't generate a response."
            )

            stock_data = result.get(
                "stock_data"
            )

        else:

            answer = str(result)

            stock_data = None

        # ====================================================
        # ADD USER MESSAGE
        # ====================================================

        history.append(
            {
                "role": "user",
                "content": message,
            }
        )

        # ====================================================
        # ADD AI RESPONSE
        # ====================================================

        history.append(
            {
                "role": "assistant",
                "content": answer,
            }
        )

        # ====================================================
        # UPDATE MARKET UI
        # ====================================================

        chart = make_chart(
            stock_data
        )

        stock_card = make_stock_card(
            stock_data
        )

        return (
            history,
            "",
            chart,
            stock_card,
        )

    except Exception as e:

        # ====================================================
        # ERROR
        # ====================================================

        error_message = (
            "Something went wrong while processing "
            "your request.\n\n"
            f"{type(e).__name__}: {e}"
        )

        history.append(
            {
                "role": "user",
                "content": message,
            }
        )

        history.append(
            {
                "role": "assistant",
                "content": error_message,
            }
        )

        return (
            history,
            "",
            empty_chart(),
            make_stock_card(None),
        )


# ============================================================
# CLEAR EVERYTHING
# ============================================================

def clear_all():

    return (
        [],
        "",
        empty_chart(),
        make_stock_card(None),
    )


# ============================================================
# CUSTOM CSS
# ============================================================

CSS = f"""

/* ==========================================================
   FONT
   ========================================================== */

@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

* {{
    font-family: 'Inter', ui-sans-serif, system-ui, -apple-system,
        'Segoe UI', sans-serif !important;
}}


/* ==========================================================
   GLOBAL
   ========================================================== */

body {{
    background: {BG} !important;
}}

.gradio-container {{
    max-width: 1450px !important;

    margin: auto !important;

    background: {BG} !important;

    color: {DARK_BROWN} !important;
}}

::-webkit-scrollbar {{
    width: 8px;
    height: 8px;
}}

::-webkit-scrollbar-track {{
    background: transparent;
}}

::-webkit-scrollbar-thumb {{
    background: {BEIGE};
    border-radius: 10px;
}}

::-webkit-scrollbar-thumb:hover {{
    background: {ACCENT};
}}


/* ==========================================================
   HERO
   ========================================================== */

.hero {{
    position: relative;
    overflow: hidden;

    margin-bottom: 22px;

    padding: 44px 46px;

    border-radius: 28px;

    background:
        radial-gradient(
            circle at 90% -10%,
            rgba(185,141,94,0.16),
            transparent 55%
        ),
        linear-gradient(
            135deg,
            #FFFDF9 0%,
            #F3E3CE 100%
        );

    border: 1px solid {BORDER};

    box-shadow:
        0 22px 55px rgba(59,42,30,0.09);
}}

.hero-eyebrow {{
    display: inline-flex;
    align-items: center;
    gap: 8px;

    padding: 6px 14px;

    margin-bottom: 16px;

    border-radius: 100px;

    background: {WHITE};

    border: 1px solid {BORDER};

    color: {BROWN};

    font-size: 11px;
    font-weight: 700;

    letter-spacing: 1px;
    text-transform: uppercase;
}}

.hero-eyebrow-dot {{
    width: 6px;
    height: 6px;

    border-radius: 50%;

    background: {ACCENT};
}}

.hero-title {{
    font-size: 40px;

    font-weight: 800;

    letter-spacing: -1.3px;
    line-height: 1.08;

    color: {DARK_BROWN};
}}

.hero-subtitle {{
    margin-top: 10px;

    color: {LIGHT_BROWN};

    font-size: 15px;
    line-height: 1.6;

    max-width: 560px;
}}


/* ==========================================================
   PANELS
   ========================================================== */

.panel {{
    background: {CARD} !important;

    border: 1px solid {BORDER} !important;

    border-radius: 26px !important;

    padding: 20px !important;

    box-shadow:
        0 18px 42px rgba(59,42,30,0.07);
}}


/* ==========================================================
   CHATBOT
   ========================================================== */

.chatbot {{
    background: {CARD} !important;

    border: none !important;
}}

.chatbot .wrap {{
    background: {CARD} !important;
}}


/*
   Gradio 6 message bubbles
*/

.message {{
    color: {DARK_BROWN} !important;

    font-size: 14.5px !important;

    line-height: 1.65 !important;
}}


/* User message */

.message.user {{
    background: {BEIGE} !important;

    color: {DARK_BROWN} !important;

    border-radius: 18px 18px 4px 18px !important;

    box-shadow: 0 4px 14px rgba(59,42,30,0.05);
}}


/* Assistant message */

.message.bot {{
    background: {WHITE} !important;

    color: {DARK_BROWN} !important;

    border: 1px solid #EEE2D2 !important;

    border-radius: 18px 18px 18px 4px !important;

    box-shadow: 0 4px 14px rgba(59,42,30,0.04);
}}


/* Make ALL text inside bubbles visible */

.message *,
.message p,
.message span,
.message div {{
    color: {DARK_BROWN} !important;
}}


/* ==========================================================
   MARKET CARD
   ========================================================== */

.stock-card {{
    background:
        linear-gradient(
            160deg,
            {WHITE} 0%,
            {LIGHT_BEIGE} 130%
        );

    border: 1px solid {BORDER};

    border-radius: 24px;

    padding: 28px;

    margin-bottom: 18px;

    box-shadow: 0 14px 34px rgba(59,42,30,0.06);
}}

.stock-card-top {{
    display: flex;

    justify-content: space-between;

    align-items: center;
}}

.stock-label {{
    color: {LIGHT_BROWN};

    font-size: 10.5px;

    font-weight: 800;

    letter-spacing: 1.4px;
}}

.stock-symbol {{
    color: {DARK_BROWN};

    font-size: 26px;

    font-weight: 800;

    letter-spacing: -0.5px;

    margin-top: 6px;
}}

.exchange-badge {{
    background: {WHITE};

    color: {BROWN};

    border: 1px solid {BORDER};

    padding: 7px 14px;

    border-radius: 20px;

    font-size: 11px;
    font-weight: 600;
}}

.stock-price {{
    color: {BROWN};

    font-size: 44px;

    font-weight: 800;

    letter-spacing: -1px;

    margin-top: 24px;
}}

.stock-price span {{
    color: {LIGHT_BROWN};

    font-size: 14px;

    font-weight: 600;

    letter-spacing: 0;
}}

.stock-source {{
    display: flex;
    align-items: center;
    gap: 6px;

    color: #A08D79;

    font-size: 11.5px;

    margin-top: 14px;

    padding-top: 14px;

    border-top: 1px dashed {BORDER};
}}


/* ==========================================================
   EMPTY MARKET CARD
   ========================================================== */

.empty-market-card {{
    background: {WHITE};

    border: 1px dashed {BORDER};

    border-radius: 24px;

    padding: 34px 28px;

    margin-bottom: 18px;

    text-align: left;
}}

.market-icon {{
    display: flex;
    align-items: center;
    justify-content: center;

    width: 42px;
    height: 42px;

    border-radius: 14px;

    background: {LIGHT_BEIGE};

    color: {BROWN};

    font-size: 20px;

    margin-bottom: 14px;
}}

.market-title {{
    color: {DARK_BROWN};

    font-size: 19px;

    font-weight: 750;
}}

.market-description {{
    color: {LIGHT_BROWN};

    font-size: 13px;

    line-height: 1.65;

    margin-top: 6px;

    max-width: 340px;
}}


/* ==========================================================
   INPUT
   ========================================================== */

textarea {{
    background: {WHITE} !important;

    color: {DARK_BROWN} !important;

    border: 1px solid #E3D3BE !important;

    border-radius: 16px !important;

    font-size: 14.5px !important;

    transition: border-color 0.15s ease, box-shadow 0.15s ease;
}}

textarea:focus {{
    border-color: {ACCENT} !important;

    box-shadow: 0 0 0 3px rgba(185,141,94,0.16) !important;
}}

textarea::placeholder {{
    color: #A6907A !important;
}}


/* ==========================================================
   BUTTONS
   ========================================================== */

button {{
    border-radius: 14px !important;

    font-weight: 700 !important;

    transition: transform 0.15s ease, background 0.15s ease,
        box-shadow 0.15s ease !important;
}}

.primary-btn {{
    background: {BROWN} !important;

    color: #FFFFFF !important;

    border: none !important;

    box-shadow: 0 10px 24px rgba(107,74,50,0.28) !important;
}}

.primary-btn:hover {{
    background: {DARK_BROWN} !important;

    transform: translateY(-1px);
}}

.secondary-btn {{
    background: {LIGHT_BEIGE} !important;

    color: {DARK_BROWN} !important;

    border: 1px solid #DFC9AB !important;

    box-shadow: none !important;
}}

.secondary-btn:hover {{
    background: {BEIGE} !important;
}}


/* ==========================================================
   PLOT
   ========================================================== */

.plot-container {{
    border-radius: 22px !important;

    overflow: hidden;
}}


/* ==========================================================
   FOOTER
   ========================================================== */

.footer {{
    text-align: center;

    color: {LIGHT_BROWN};

    font-size: 12px;
    font-weight: 500;

    letter-spacing: 0.3px;

    padding: 26px 20px 10px;
}}

"""


# ============================================================
# GRADIO APP
# ============================================================

with gr.Blocks(
    title="Financial Assistant",
) as demo:

    # ========================================================
    # HERO
    # ========================================================

    gr.HTML(
        """
        <div class="hero">

            <div class="hero-eyebrow">
                <span class="hero-eyebrow-dot"></span>
                AI Market Intelligence
            </div>

            <div class="hero-title">
                Financial Assistant
            </div>

            <div class="hero-subtitle">
                Ask natural-language questions about stocks and markets.
                Powered by Claude, the Model Context Protocol, and
                live data from EODHD.
            </div>

        </div>
        """
    )


    # ========================================================
    # MAIN CONTENT
    # ========================================================

    with gr.Row():

        # ====================================================
        # LEFT
        # ====================================================

        with gr.Column(
            scale=7,
            elem_classes="panel",
        ):

            chatbot = gr.Chatbot(
                label="AI Market Analyst",

                height=480,

                elem_classes="chatbot",
            )


            # =================================================
            # INPUT
            # =================================================

            with gr.Row():

                message = gr.Textbox(
                    show_label=False,

                    placeholder=(
                        "Ask something like "
                        "\"What's Tesla's price?\""
                    ),

                    lines=2,

                    scale=5,
                )


                send = gr.Button(
                    "Analyze",

                    variant="primary",

                    elem_classes="primary-btn",

                    scale=1,
                )


            clear = gr.Button(
                "Clear conversation",

                elem_classes="secondary-btn",
            )


        # ====================================================
        # RIGHT
        # ====================================================

        with gr.Column(
            scale=5,
            elem_classes="panel",
        ):

            stock_card = gr.HTML(
                value=make_stock_card(None)
            )

            chart = gr.Plot(
                value=empty_chart(),

                show_label=False,
            )


    # ========================================================
    # FOOTER
    # ========================================================

    gr.HTML(
        """
        <div class="footer">
            Financial Assistant
            · MCP
            · Claude
            · EODHD
        </div>
        """
    )


    # ========================================================
    # EVENTS
    # ========================================================

    send.click(
        fn=process_message,

        inputs=[
            message,
            chatbot,
        ],

        outputs=[
            chatbot,
            message,
            chart,
            stock_card,
        ],
    )


    message.submit(
        fn=process_message,

        inputs=[
            message,
            chatbot,
        ],

        outputs=[
            chatbot,
            message,
            chart,
            stock_card,
        ],
    )


    clear.click(
        fn=clear_all,

        inputs=[],

        outputs=[
            chatbot,
            message,
            chart,
            stock_card,
        ],
    )


# ============================================================
# LAUNCH
# ============================================================

if __name__ == "__main__":

    demo.launch(
        server_name=HOST,

        server_port=PORT,

        css=CSS,

        theme=gr.themes.Base(
            primary_hue="orange",
            neutral_hue="stone",
        ),
    )