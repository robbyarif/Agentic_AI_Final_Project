import asyncio
from typing import TypedDict, List, Dict, Any, Optional
from langchain_core.runnables import RunnableConfig
from langgraph.graph import StateGraph, START, END

# Define the shared graph state
class DebateState(TypedDict):
    # Core stock data and context
    stock_id: str
    current_price: float
    change_desc: str
    data_packet: str
    metrics: Dict[str, Any]
    actual_date: str
    
    # State tracking across rounds
    rounds_completed: int
    max_rounds: int
    mode: str  # "cli" or "gui"
    
    # History of agent calls (system-compatible)
    history_tech: List[Dict[str, str]]
    history_fund: List[Dict[str, str]]
    
    # Responses of the current turn
    tech_reply: str
    fund_reply: str
    supervisor_verdict: str
    
    # Cumulative responses across all turns
    tech_replies: List[str]
    fund_replies: List[str]
    supervisor_verdicts: List[str]
    
    # Final resolutions
    final_decision: str
    is_deadlock: bool

def _truncate_data_packet(data_packet: str) -> str:
    """Strip the verbose raw price/flow tables from the data packet for Round 2+ calls.
    Keeps the Key Quantified Metrics block and discards the raw tables to prevent
    accumulated context size from exceeding limits.
    """
    marker = "### Technical Data (Last 10 Trading Days)"
    idx = data_packet.find(marker)
    if idx != -1:
        return (
            data_packet[:idx].strip()
            + "\n\n[Raw price/flow/margin/institutional tables omitted in this round "
              "— agents already received full tables in Round 1. "
              "Refer to the Key Quantified Metrics above for all numerical anchors.]"
        )
    return data_packet[:2000] + "\n\n[Truncated to reduce token count]"

# Node 1: Technical Analyst Node
async def tech_analyst_node(state: DebateState, config: RunnableConfig) -> Dict[str, Any]:
    configurable = config.get("configurable", {})
    agent_tech = configurable.get("agent_tech")
    on_node_start = configurable.get("on_node_start")
    on_node_end = configurable.get("on_node_end")
    
    if on_node_start:
        await on_node_start("tech_analyst", state)
        
    stock_id = state["stock_id"]
    round_num = state["rounds_completed"] + 1
    
    if round_num == 1:
        tech_input = (
            f"Here is the complete stock data packet for {stock_id}:\n{state['data_packet']}\n\n"
            f"Please present your Round 1 technical analysis and issue your BUY, HOLD, or SELL stance with reasoning."
        )
    else:
        packet_ref = _truncate_data_packet(state["data_packet"])
        tech_input = (
            f"[Round {round_num} — Red Teamer's last argument]\n{state['fund_reply']}\n\n"
            f"[Abbreviated data reference — full tables provided in Round 1]\n{packet_ref}\n\n"
            f"Please rebut the Red Teamer's specific points using hard numbers. "
            f"Defend or revise your stance and clearly state your final recommendation."
        )
        
    # Call the agent
    if hasattr(agent_tech, "reply"):
        if state["mode"] == "gui":
            tech_reply = await asyncio.to_thread(agent_tech.reply, tech_input, state["history_tech"])
        else:
            tech_reply = agent_tech.reply(tech_input, state["history_tech"])
    else:
        tech_reply = "Error: agent_tech not configured."
        
    new_history = list(state.get("history_tech", []))
    new_history.append({"role": "user", "content": tech_input})
    new_history.append({"role": "assistant", "content": tech_reply})
    new_history = new_history[-4:]
    
    replies = list(state.get("tech_replies", []))
    replies.append(tech_reply)
    
    updates = {
        "tech_reply": tech_reply,
        "tech_replies": replies,
        "history_tech": new_history
    }
    
    if on_node_end:
        temp_state = state.copy()
        temp_state.update(updates)
        await on_node_end("tech_analyst", tech_reply, temp_state)
        
    return updates

# Node 2: Red Teamer Node
async def red_teamer_node(state: DebateState, config: RunnableConfig) -> Dict[str, Any]:
    configurable = config.get("configurable", {})
    agent_fund = configurable.get("agent_fund")
    on_node_start = configurable.get("on_node_start")
    on_node_end = configurable.get("on_node_end")
    
    if on_node_start:
        await on_node_start("red_teamer", state)
        
    stock_id = state["stock_id"]
    round_num = state["rounds_completed"] + 1
    
    if round_num == 1:
        fund_input = (
            f"Here is the stock data packet for {stock_id}:\n{state['data_packet']}\n\n"
            f"The Lead Analyst has presented the following analysis:\n{state['tech_reply']}\n\n"
            f"Please present your Round 1 contrarian analysis based on valuations and institutional flows, "
            f"and challenge the Lead Analyst's stance or point out potential tail risks."
        )
    else:
        packet_ref = _truncate_data_packet(state["data_packet"])
        fund_input = (
            f"[Round {round_num} — Lead Analyst's rebuttal]\n{state['tech_reply']}\n\n"
            f"[Abbreviated data reference — full tables provided in Round 1]\n{packet_ref}\n\n"
            f"DO NOT repeat your Round 1 arguments. Add only NEW evidence or angles. "
            f"State your final verdict in one sentence with one key number."
        )
        
    # Call the agent
    if hasattr(agent_fund, "reply"):
        if state["mode"] == "gui":
            fund_reply = await asyncio.to_thread(agent_fund.reply, fund_input, state["history_fund"])
        else:
            fund_reply = agent_fund.reply(fund_input, state["history_fund"])
    else:
        fund_reply = "Error: agent_fund not configured."
        
    new_history = list(state.get("history_fund", []))
    new_history.append({"role": "user", "content": fund_input})
    new_history.append({"role": "assistant", "content": fund_reply})
    new_history = new_history[-4:]
    
    replies = list(state.get("fund_replies", []))
    replies.append(fund_reply)
    
    updates = {
        "fund_reply": fund_reply,
        "fund_replies": replies,
        "history_fund": new_history
    }
    
    if on_node_end:
        temp_state = state.copy()
        temp_state.update(updates)
        await on_node_end("red_teamer", fund_reply, temp_state)
        
    return updates

# Node 3: Supervisor Node
async def supervisor_node(state: DebateState, config: RunnableConfig) -> Dict[str, Any]:
    configurable = config.get("configurable", {})
    agent_supervisor = configurable.get("agent_supervisor")
    on_node_start = configurable.get("on_node_start")
    on_node_end = configurable.get("on_node_end")
    
    round_num = state["rounds_completed"] + 1
    
    # In GUI mode, if it's round 1, we skip LLM and automatically return CONTINUE_DEBATE: YES
    if state["mode"] == "gui" and round_num == 1:
        verdict = "CONTINUE_DEBATE: YES"
        vers = list(state.get("supervisor_verdicts", []))
        vers.append(verdict)
        updates = {
            "supervisor_verdict": verdict,
            "supervisor_verdicts": vers,
            "rounds_completed": round_num
        }
        # In GUI mode round 1, we do not trigger on_node_start or on_node_end for supervisor 
        # since it's an internal transition that immediately loops back.
        return updates
        
    if on_node_start:
        await on_node_start("supervisor", state)
        
    stock_id = state["stock_id"]
    
    if state["mode"] == "gui":
        # Reconstruct full debate transcript for GUI (which evaluates at the end)
        transcript = (
            f"Stock Ticker: {stock_id} | Price: {state['current_price']} TWD | Date: {state['actual_date']}\n\n"
            f"## Debate History:\n"
            f"1. [Round 1 - Cathie Wood]:\n{state['tech_replies'][0]}\n\n"
            f"2. [Round 1 - Michael Burry]:\n{state['fund_replies'][0]}\n\n"
            f"3. [Round 2 - Cathie Wood]:\n{state['tech_replies'][1]}\n\n"
            f"4. [Round 2 - Michael Burry]:\n{state['fund_replies'][1]}\n"
        )
        supervisor_input = f"Review the debate and write your final decision report:\n{transcript}"
    else:
        # CLI Mode
        prev_verdict = state["supervisor_verdicts"][-1] if state["supervisor_verdicts"] else "N/A (first round)"
        supervisor_input = (
            f"You are reviewing Round {round_num} of {state['max_rounds']} maximum rounds.\n\n"
            f"Stock: {stock_id} | Price: {state['current_price']} TWD | Date: {state['actual_date']}\n\n"
            f"--- Round {round_num} Lead Analyst ---\n{state['tech_reply']}\n\n"
            f"--- Round {round_num} Red Teamer ---\n{state['fund_reply']}\n\n"
            f"--- Previous Supervisor Verdict (if any) ---\n{prev_verdict}\n\n"
            f"Instructions:\n"
            f"1. Issue your updated verdict following the required output structure.\n"
            f"2. If you have sufficient evidence for a confident final decision, end with: CONTINUE_DEBATE: NO\n"
            f"3. If more rounds are needed to resolve a genuine disagreement, end with: CONTINUE_DEBATE: YES\n"
            f"   (Remaining rounds available: {state['max_rounds'] - round_num})\n"
            f"4. If this is Round {state['max_rounds']} (the last allowed round), you MUST end with: CONTINUE_DEBATE: NO\n"
        )
        
    if hasattr(agent_supervisor, "reply"):
        if state["mode"] == "gui":
            verdict = await asyncio.to_thread(agent_supervisor.reply, supervisor_input)
        else:
            verdict = agent_supervisor.reply(supervisor_input)
    else:
        verdict = "Error: agent_supervisor not configured."
        
    vers = list(state.get("supervisor_verdicts", []))
    vers.append(verdict)
    
    updates = {
        "supervisor_verdict": verdict,
        "supervisor_verdicts": vers,
        "rounds_completed": round_num
    }
    
    if on_node_end:
        temp_state = state.copy()
        temp_state.update(updates)
        await on_node_end("supervisor", verdict, temp_state)
        
    return updates

# Node 4: Decision Synthesis Node
async def decision_synthesis_node(state: DebateState, config: RunnableConfig) -> Dict[str, Any]:
    verdict = state["supervisor_verdict"]
    mode = state["mode"]
    
    is_deadlock = (
        "僵局" in verdict
        or "無共識" in verdict
        or "DEADLOCK" in verdict.upper()
        or "NO CONSENSUS" in verdict.upper()
    )
    
    final_decision = "HOLD"
    if not is_deadlock:
        verdict_upper = verdict.upper()
        if mode == "gui":
            if '[BUY]' in verdict_upper or '**BUY**' in verdict_upper or 'FINAL DECISION**: BUY' in verdict_upper:
                final_decision = 'BUY'
            elif '[SELL]' in verdict_upper or '**SELL**' in verdict_upper or 'AVOID' in verdict_upper or 'FINAL DECISION**: SELL' in verdict_upper:
                final_decision = 'SELL'
            else:
                final_decision = 'HOLD'
        else:
            if "BUY" in verdict_upper or "買入" in verdict:
                final_decision = "BUY"
            elif (
                "SELL" in verdict_upper
                or "AVOID" in verdict_upper
                or "賣出" in verdict
                or "避開" in verdict
            ):
                final_decision = "SELL"
            elif (
                "HOLD" in verdict_upper
                or "觀望" in verdict
                or "持平" in verdict
            ):
                final_decision = "HOLD"
                
    return {
        "final_decision": final_decision,
        "is_deadlock": is_deadlock
    }

# Conditional routing logic after supervisor node
def supervisor_router(state: DebateState):
    verdict = state["supervisor_verdict"]
    rounds_completed = state["rounds_completed"]
    max_rounds = state["max_rounds"]
    mode = state["mode"]
    
    if mode == "gui":
        if rounds_completed >= max_rounds:
            return "decision_synthesis"
        else:
            return "tech_analyst"
    else:
        # CLI Mode check for early exit signal
        verdict_upper = verdict.upper()
        if "CONTINUE_DEBATE: NO" in verdict_upper or rounds_completed >= max_rounds:
            return "decision_synthesis"
        else:
            return "tech_analyst"

# Build and compile StateGraph
workflow = StateGraph(DebateState)

# Add nodes
workflow.add_node("tech_analyst", tech_analyst_node)
workflow.add_node("red_teamer", red_teamer_node)
workflow.add_node("supervisor", supervisor_node)
workflow.add_node("decision_synthesis", decision_synthesis_node)

# Add edges
workflow.add_edge(START, "tech_analyst")
workflow.add_edge("tech_analyst", "red_teamer")
workflow.add_edge("red_teamer", "supervisor")

# Add conditional routing
workflow.add_conditional_edges(
    "supervisor",
    supervisor_router,
    {
        "tech_analyst": "tech_analyst",
        "decision_synthesis": "decision_synthesis"
    }
)

workflow.add_edge("decision_synthesis", END)

debate_graph = workflow.compile()
