"""
live_rl_agent.py
The "Live Brain" for Component 3, connected to the live SHARP APIs.
"""

import os
import time
import logging
import requests
from dotenv import load_dotenv
import torch
from app.policy_metrics_logger import PolicyMetricsLogger

load_dotenv()

# Import your Component 3 modules
from app.training_manager import TrainingManager
from app.dueling_dqn import RecoveryAction
from app.arbitration_trace_logger import ArbitrationTraceLogger
from app.state_assembler import StateAssembler
from app.dueling_dqn import DuelingDQN, ACTION_SPACE
from app.action_selector import ActionSelector
from app.hybrid_arbitration import HybridArbitrator, PolicyOutcome, SeverityLevel, ArbitrationMode

DECISION_ENGINE_URL = "http://localhost:8000"
ML_BACKEND_URL = "http://localhost:8002"

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
log = logging.getLogger(__name__)

def main():
    log.info("🚀 Starting Live RL Agent (Component 3) connected to live APIs...")
    
    # Initialize Component 3 modules
    assembler = StateAssembler() 
    policy_net = DuelingDQN(state_dim=55, action_dim=11)
    policy_net = training_manager.get_policy_net()
    # Low epsilon for live inference (mostly exploits learned knowledge)
    action_selector = ActionSelector(policy_net, epsilon_start=0.5, epsilon_end=0.3)
    arbitrator = HybridArbitrator(mode=ArbitrationMode.HYBRID)
    trace_logger = ArbitrationTraceLogger(log_dir="outputs")
    policy_logger = PolicyMetricsLogger(log_dir="outputs")
    
    processed_anomaly_ids = set()
    
    log.info(f"🔗 Decision Engine: {DECISION_ENGINE_URL}")
    log.info(f"🔗 ML Backend: {ML_BACKEND_URL}")
    log.info("👂 Listening for new anomalies...")
    
    while True:
        try:
            # 1. Fetch recent anomalies from Decision Engine API
            resp = requests.get(f"{DECISION_ENGINE_URL}/api/anomalies/recent", timeout=5)
            resp.raise_for_status()
            anomalies = resp.json()
            
            for anomaly in anomalies:
                anomaly_id = anomaly.get('id')
                if not anomaly_id or anomaly_id in processed_anomaly_ids:
                    continue
                
                service_id = anomaly.get('service_id', 'payment-service')
                severity_str = anomaly.get('severity', 'MEDIUM').upper()
                
                try:
                    severity = SeverityLevel[severity_str]
                except KeyError:
                    severity = SeverityLevel.MEDIUM

                log.info(f"\n🚨 New Anomaly Detected: {anomaly_id} on {service_id} (Severity: {severity.value})")
                
                # 2. Ask Component 2 for its Rule-based recommendation
                rule_resp = requests.post(f"{DECISION_ENGINE_URL}/api/decisions/evaluate/{anomaly_id}", timeout=5)
                rule_data = rule_resp.json() if rule_resp.status_code == 200 else {}
                
                rule_action = rule_data.get('action', 'NO_ACTION')
                rule_confidence = rule_data.get('confidence', 0.8)
                rule_outcome_str = rule_data.get('policy_outcome', 'AUTO_EXECUTE')
                
                try:
                    rule_outcome = PolicyOutcome[rule_outcome_str]
                except KeyError:
                    rule_outcome = PolicyOutcome.AUTO_EXECUTE
                    
                log.info(f"📜 Rule Engine recommends: {rule_action} (Conf: {rule_confidence}, Outcome: {rule_outcome.value})")
                
                # 3. Assemble the 55-dim State Vector (Your Novelty!)
                log.info("🧠 Assembling 55-dim state vector (Anomaly + GCN + Telemetry)...")
                state_vector = assembler.assemble(service_id=service_id, anomaly_id=anomaly_id)
                                # 3.5. Get RL Engine Recommendation
                rl_action_enum = action_selector.select_action(state_vector)
                rl_action = rl_action_enum.value
                
                # Record this action for future training evaluation
                score_before = float(anomaly.get('anomaly_score', 0.5))
                training_manager.record_action(service_id, state_vector, rl_action_enum, score_before)

                                # Real Q-value snapshot from the live policy network
                with torch.no_grad():
                    q = policy_net(torch.FloatTensor(state_vector).unsqueeze(0))
                    q_values = {a.value: round(float(q[0][i]), 3)
                                for i, a in enumerate(ACTION_SPACE)}
                policy_logger.log(
                    policy_version="v0.1.0-shadow",
                    arbitration_mode=arbitrator.mode.value,
                    total_episodes=len(processed_anomaly_ids),
                    q_values=q_values,
                )
                
                # 4. Get RL Engine Recommendation
                rl_action_enum = action_selector.select_action(state_vector)
                rl_action = rl_action_enum.value
                rl_confidence = 0.78 # Mocked for demo (in production, derived from Q-value softmax)
                
                log.info(f"🤖 RL Engine recommends: {rl_action} (Confidence: {rl_confidence})")
                
                # 5. Hybrid Arbitration (The Traffic Cop)
                decision = arbitrator.decide(
                    rule_action=rule_action,
                    rule_confidence=rule_confidence,
                    rule_outcome=rule_outcome,
                    rl_action=rl_action,
                    rl_confidence=rl_confidence,
                    severity=severity
                )
                
                log.info(f"⚖️ ARBITRATION DECISION: {decision['winning_engine']} wins!")
                log.info(f"💡 Reason: {decision['reason']}")
                log.info(f"✅ Final Action to Execute: {decision['winning_action']}")
                
                                # Persist the full trace for the frontend to read
                trace = trace_logger.build_trace(
                    decision_id=anomaly_id,
                    rule_recommendation={
                        "action": rule_action,
                        "confidence": rule_confidence,
                        "policy_outcome": rule_outcome.value,
                    },
                    rl_recommendation={
                        "action": rl_action,
                        "confidence": rl_confidence,
                    },
                    context={
                        "severity": severity.value,
                        "anomaly_kind": anomaly.get("metric", "UNKNOWN"),
                        "service_id": service_id,
                    },
                    arbitration_result=decision,
                )
                trace_logger.persist_trace(trace)
                # 6. (Optional) Send the winning action to the ML Backend
                if decision['winning_action'] != 'NO_ACTION':
                    log.info(f"🚀 Sending action '{decision['winning_action']}' to ML Backend...")
                    # action_url = f"{ML_BACKEND_URL}/api/live/{service_id}/{decision['winning_action'].lower()}"
                    # exec_resp = requests.post(action_url, timeout=5)
                    # log.info(f"Execution Response: {exec_resp.status_code}")
                
                processed_anomaly_ids.add(anomaly_id)

                            # 7. Evaluate past actions and train the brain
            training_manager.evaluate_and_learn(anomalies)
                
        except requests.exceptions.RequestException as e:
            log.warning(f"API Connection issue (is the service running?): {e}")
        except Exception as e:
            log.error(f"Error in live loop: {e}")
            
        # Poll every 10 seconds
        time.sleep(10)

if __name__ == "__main__":
    main()