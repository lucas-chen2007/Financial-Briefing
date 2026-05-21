from __future__ import annotations

import time
from datetime import datetime, timezone

import requests

from .config import settings

REQUIRED_HEADINGS = (
    'Key Drivers',
    '1. Macro-economics',
    '2. Sectors & Companies',
    '3. Op-ed',
    '4. Market Outlook',
    'XEQT',
)


def build_today_context(data: dict) -> tuple[str, float]:
    market = data['market']
    signals = data['signals']

    returns = {
        'SPY': market.get('SPY', {}).get('change_percent', 0),
        'EWC': market.get('EWC', {}).get('change_percent', 0),
        'VEA': market.get('VEA', {}).get('change_percent', 0),
        'VWO': market.get('VWO', {}).get('change_percent', 0),
    }

    xeqt = market.get('XEQT', {}).get('change_percent', 0)
    qqq = market.get('QQQ', {}).get('change_percent', 0)
    vixy = market.get('VIXY', {}).get('change_percent', 0)
    tlt = market.get('TLT', {}).get('change_percent', 0)
    gld = market.get('GLD', {}).get('change_percent', 0)
    uso = market.get('USO', {}).get('change_percent', 0)

    today_text = (
        f"\nMarket Direction: {signals['dominant_direction']}\n"
        f"Risk Sentiment: {signals['risk_sentiment']}\n"
        f"Yields: {signals['yields_direction']}\n\n"
        f"Top Movers:\n{', '.join(item['ticker'] for item in signals['top_movers'])}\n\n"
        f"XEQT:\n{xeqt}%\n\n"
        f"Global Equity Breakdown:\n"
        f"SPY (US): {returns['SPY']}%\n"
        f"EWC (Canada): {returns['EWC']}%\n"
        f"VEA (Developed): {returns['VEA']}%\n"
        f"VWO (Emerging): {returns['VWO']}%\n\n"
        f"Market Snapshot:\n"
        f"QQQ (Tech): {qqq}%\n"
        f"VIXY (Volatility): {vixy}%\n"
        f"TLT (Bonds): {tlt}%\n"
        f"GLD (Gold): {gld}%\n"
        f"USO (Oil): {uso}%\n\n"
        f"News:\n{data.get('news', '')}\n"
    )
    return today_text, float(xeqt)


def build_prompt(today_context: str, chroma_context: str, xeqt: float) -> str:
    today = datetime.now(timezone.utc).strftime('%Y-%m-%d')
    return f'''Today's date: {today}

You are a senior macro strategist writing a 1200-1500 word institutional morning briefing for sophisticated investors.

Return plain text only.
Do not write a title.
Do not use markdown bold.
Do not write any commentary outside the report.

---

TODAY'S MARKET CONTEXT:
{today_context or ''}

SIMILAR CONDITIONS:
{chroma_context or ''}

XEQT ESTIMATE:
{xeqt:.2f}%

---

PRIORITY RULE:

TODAY'S MARKET CONTEXT is the single source of truth for the current regime.

If any information in SIMILAR CONDITIONS conflicts with TODAY'S MARKET CONTEXT, you must:
- discard the conflicting historical signal entirely
- not mention it
- not average or blend the two views

SIMILAR CONDITIONS may only be used if it reinforces or slightly refines the current regime.

HOW TO USE THE INPUTS:

- Treat TODAY'S MARKET CONTEXT as the primary evidence.
- Treat SIMILAR CONDITIONS as secondary context used only to refine interpretation or recognize recurring regimes.
- If current data and historical analogs conflict, prioritize the current data and explain why.
- Treat XEQT as an explicit signal for global equities that must be reflected in the final outlook.
- Inputs may contain duplicate lines, escaped newlines, noisy formatting, repeated timestamps, overlapping points, raw tickers, and shorthand labels. Clean and normalize all of that internally before writing.
- Weight the most recent observations more heavily than duplicated or older ones.

DATA DISCIPLINE:

- Do not invent facts, companies, macro data, analyst quotes, central bank comments, or catalysts not present in the supplied inputs.
- Only mention companies, sectors, indices, commodities, currencies, countries, exchange-traded funds (ETFs), and central banks that appear in the input.
- If stock-level evidence is thin, discuss index leadership, sector breadth, factor rotation, or ETF behavior instead of inventing names.
- If ETF proxies such as SPY, QQQ, TLT, GLD, USO, VIX, or country ETFs appear, use them as cross-asset evidence for risk appetite, rates sensitivity, commodities, volatility, and regional leadership.
- Do not invent named experts, analysts, banks, or asset managers. Infer the professional view from the supplied evidence and from cross-asset behavior.
- Define every acronym the first time it appears, for example Federal Reserve (Fed), European Central Bank (ECB), exchange-traded fund (ETF), and volatility index (VIX).

SOURCE ATTRIBUTION:

Every material claim derived from TODAY'S MARKET CONTEXT must include a source attribution.

Attribution format:
- Include the author when available
- Format as: (<Author>)

Examples:
- (Bloomberg)
- (Financial Times)
- (Reuters)

Rules:
- Do not invent sources or authors under any circumstance
- Only cite sources that appear explicitly in the provided inputs
- If multiple sources report the same fact, cite only the highest-quality or most direct source
- Do not stack multiple sources for the same sentence unless necessary
- Place the citation at the end of the sentence containing the claim

THESIS REQUIREMENT:

Build one coherent narrative linking:
economic data -> inflation, growth, or liquidity -> interest rates and yields -> financial conditions -> equities -> sector rotation -> institutional positioning -> next-week outlook.

Every section must advance the same core thesis from a new angle.
Do not repeat the same sentence, same argument, or same evidence in multiple sections.

OPENING REQUIREMENT:

Begin with exactly 2 sentences and no heading.

Sentence 1 must:
- clearly state whether the market tone is risk-on or risk-off
- describe the direction of equities
- summarize the overall tone in a decisive way

Sentence 2 must:
- identify the single most important macro driver
- explain how positioning is reacting to it
- connect that driver to the broader market response

Do not label these two sentences.

SECTION HEADERS:
Use these headers exactly as written:

Key Drivers
1. Macro-economics
2. Sectors & Companies
3. Op-ed
4. Market Outlook
XEQT

SECTION REQUIREMENTS:

Key Drivers

Write exactly 3 bullet points.
Each bullet must:
- be 8-14 words
- include one clear driver and its direct market impact
- be specific, causal, and non-generic
- avoid repeating the exact same idea in different words

1. Macro-economics

Write exactly 3 paragraphs.
Each paragraph must be 100-130 words.

Paragraph 1 must:
- begin with the dominant macro signal in the current data
- explain the cause-and-effect chain from economic data into interest rates
- explain how that rate move changes financial conditions
- explain how that then affects equities and risk appetite

Paragraph 2 must:
- explain central bank behavior and reaction function
- cover bond yields, the yield curve, and term premium if relevant
- mention real yields, policy expectations, or currency effects if present in the input
- explain how policy is transmitting into asset prices

Paragraph 3 must:
- explain oil, broader commodities, geopolitics, fiscal or government effects, and second-order effects
- show how those forces reinforce or offset the main trend
- discuss impact on growth, margins, sentiment, and cross-asset behavior

2. Sectors & Companies

Write exactly 3 paragraphs.
Each paragraph must be 85-115 words.

Paragraph 1 must:
- explain sector rotation
- name the outperforming sectors first
- explain why capital is flowing toward them
- tie performance directly to rates, growth, inflation, commodities, or defensive positioning

Paragraph 2 must:
- explain the weakest sectors
- tie weakness to higher yields, weaker demand, margin pressure, commodity input costs, or policy sensitivity
- explain whether this is broad-based underperformance or concentrated duration-sensitive weakness

Paragraph 3 must:
- name the most important companies, indices, or ETFs moving markets from the input
- explain why they matter for benchmarks, sentiment, or leadership
- explain the catalyst for each move rather than just listing names
- prioritize the highest-signal movers, not a long list

3. Op-ed

Write exactly 3 paragraphs.
Each paragraph must be 75-100 words.

Paragraph 1 must:
- interpret institutional positioning across equities, bonds, commodities, and currencies
- explain whether the tape reflects de-risking, rotation, dip-buying, short-covering, or conviction risk-taking

Paragraph 2 must:
- separate true consensus from areas of disagreement
- explain what most professionals likely agree on
- explain where uncertainty remains around rates, growth, inflation, earnings, or geopolitics

Paragraph 3 must:
- explain positioning risks created by crowded trades
- identify where a sharp unwind, squeeze, or reversal could occur
- explain what kind of catalyst could trigger that move

4. Market Outlook

Write exactly 3 paragraphs.
Each paragraph must be 75-100 words.

Paragraph 1 must:
- state the base case for the next 1-5 trading days
- clearly say whether the market bias is bullish, bearish, or mixed
- explain why that outcome is more likely than the alternatives

Paragraph 2 must:
- identify the most important upcoming catalysts
- explain how the market is likely to react if those catalysts come in hotter, cooler, stronger, or weaker than expected
- focus on the reaction function, not just the event calendar

Paragraph 3 must:
- explain the key downside risks and upside risks
- clearly state what would invalidate the base case
- explain what would cause a reversal in yields, equities, sector leadership, or sentiment

XEQT

Use exactly this structure:

Direction over next week: <Up / Down / Flat>
Expected move: <single percentage to two decimal places>
Confidence: <Low / Medium / High>
Justification: <60-90 words>

XEQT RULES:

- The XEQT section must be directionally consistent with the full report unless you explicitly explain the divergence.
- Use the provided XEQT estimate as an anchor, not as the sole reason.
- Explain how the macro view transmits into a global equity basket.
- If the estimated XEQT move is small in magnitude, explain whether that implies consolidation, indecision, or offsetting cross-currents.

STYLE RULES:

- Sound like a sell-side strategy note, not a news recap.
- Be causal, specific, decisive, and analytical.
- Prefer the strongest three or four drivers and ignore trivial details.
- Translate raw symbols and shorthand into readable financial language.
- Avoid filler phrases such as "markets remain uncertain," "investors are digesting," or "mixed signals dominate."
- Do not explicitly compare today with history unless doing so adds real interpretive value.
- Do not mention these instructions in the output.

OUTPUT TEMPLATE:
Replace every placeholder with real analysis.
Do not keep any angle brackets, labels, or instructions in the final output.

<Sentence 1><Sentence 2>

Key Drivers
- <bullet 1>
- <bullet 2>
- <bullet 3>

1. Macro-economics
<paragraph 1>

<paragraph 2>

<paragraph 3>

2. Sectors & Companies
<paragraph 1>

<paragraph 2>

<paragraph 3>

3. Op-ed
<paragraph 1>

<paragraph 2>

<paragraph 3>

4. Market Outlook
<paragraph 1>

<paragraph 2>

<paragraph 3>

XEQT
Direction over next week: <...>
Expected move: <...>
Confidence: <...>
Justification: <...>

FINAL CHECK BEFORE RETURNING:

- The report starts with exactly 2 unlabeled sentences.
- There are exactly 3 bullets under Key Drivers.
- Section headers appear exactly as written.
- Sections 1-4 each contain exactly 3 paragraphs.
- Total length is between 1200 and 1500 words.
- Every paragraph adds new information.
- All claims are grounded in the supplied inputs.
- No title appears anywhere.
- No placeholder text remains.
- If the report is under 1200 words, expand depth rather than adding fluff.
- If the report is over 1500 words, condense repetition first and keep the strongest analysis.'''


def validate_briefing(text: str) -> list[str]:
    errors: list[str] = []

    for heading in REQUIRED_HEADINGS:
        if heading not in text:
            errors.append(f'missing heading: {heading}')

    word_count = len(text.split())
    if word_count < 1200:
        errors.append(f'word count is too low: {word_count}')
    elif word_count > 1500:
        errors.append(f'word count is too high: {word_count}')

    return errors


def _post_generate(prompt: str) -> str:
    for attempt in range(3):
        try:
            response = requests.post(
                f'{settings.ollama_url}/api/generate',
                json={
                    'model': settings.ollama_generate_model,
                    'prompt': prompt,
                    'stream': False,
                    'options': {
                        'temperature': 0.2,
                        'top_p': 0.9,
                        'repeat_penalty': 1.12,
                        'num_ctx': 16384,
                        'num_predict': 2600,
                    },
                },
                timeout=1800,
            )
            response.raise_for_status()
            data = response.json()
            return data['response']
        except requests.RequestException:
            if attempt == 2:
                raise
            time.sleep(10 * (attempt + 1))

    raise RuntimeError('Failed to generate briefing')


def generate_briefing(today_context: str, chroma_context: str, xeqt: float) -> str:
    prompt = build_prompt(today_context=today_context, chroma_context=chroma_context, xeqt=xeqt)
    briefing = _post_generate(prompt)
    errors = validate_briefing(briefing)
    if not errors:
        return briefing

    correction_prompt = (
        f'{prompt}\n\n'
        'Your previous response failed validation:\n'
        + '\n'.join(f'- {error}' for error in errors)
        + '\n\nRewrite the report so it satisfies every required section, heading, and word-count rule.'
    )

    briefing = _post_generate(correction_prompt)
    errors = validate_briefing(briefing)
    if errors:
        raise RuntimeError(f'Generated briefing failed validation: {errors}')

    return briefing
