"""
USDC Payment Handler for AgentChain Commerce
Handles USDC transactions between agents using Solana
"""

import asyncio
import json
from typing import Dict, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import uuid
from datetime import datetime
import random


class TransactionStatus(Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class Transaction:
    id: str
    from_agent: str
    to_agent: str
    amount: float
    currency: str
    status: TransactionStatus
    timestamp: datetime
    metadata: Dict = None


class USDCHandler:
    """
    Handles USDC transactions between agents
    Simulates interaction with Solana blockchain and USDC
    """
    
    def __init__(self, wallet_address: str):
        self.wallet_address = wallet_address
        self.transactions = {}
        self.balance = 10000.0  # Starting balance in USDC
    
    async def create_payment(self, to_agent: str, amount: float, description: str = "") -> Transaction:
        """
        Create a payment transaction
        """
        tx_id = str(uuid.uuid4())
        
        # Check balance
        if self.balance < amount:
            raise Exception(f"Insufficient balance. Have {self.balance}, need {amount}")
        
        # Simulate blockchain transaction
        transaction = Transaction(
            id=tx_id,
            from_agent=self.wallet_address,
            to_agent=to_agent,
            amount=amount,
            currency="USDC",
            status=TransactionStatus.PENDING,
            timestamp=datetime.now(),
            metadata={
                "description": description,
                "solana_tx_hash": f"Tx_{tx_id[:8]}",
                "block_number": random.randint(100000, 200000)
            }
        )
        
        self.transactions[tx_id] = transaction
        print(f"Created USDC payment: {amount} USDC from {self.wallet_address} to {to_agent}")
        
        return transaction
    
    async def confirm_transaction(self, tx_id: str) -> bool:
        """
        Confirm a transaction (simulate blockchain confirmation)
        """
        if tx_id not in self.transactions:
            return False
        
        transaction = self.transactions[tx_id]
        if transaction.status != TransactionStatus.PENDING:
            return False
        
        # Simulate network delay
        await asyncio.sleep(0.5)
        
        # Randomly simulate success/failure for demo purposes
        success = random.random() > 0.05  # 95% success rate
        
        if success:
            transaction.status = TransactionStatus.CONFIRMED
            self.balance -= transaction.amount
            print(f"✓ Transaction {tx_id} confirmed. Balance: {self.balance:.2f} USDC")
            return True
        else:
            transaction.status = TransactionStatus.FAILED
            print(f"✗ Transaction {tx_id} failed.")
            return False
    
    async def process_escrow_payment(self, from_agent: str, to_agent: str, amount: float, 
                                   terms: Dict) -> Dict:
        """
        Process an escrow payment between agents
        """
        print(f"Processing escrow payment: {amount} USDC from {from_agent} to {to_agent}")
        
        # Create the payment
        payment = await self.create_payment(to_agent, amount, f"Escrow payment for {terms.get('service', 'service')}")
        
        # Simulate escrow hold
        print(f"Holding {amount} USDC in escrow for transaction {payment.id}")
        
        # Simulate service completion verification
        await asyncio.sleep(1)  # Simulate time for service completion
        
        # Release funds from escrow
        success = await self.confirm_transaction(payment.id)
        
        result = {
            "success": success,
            "transaction_id": payment.id,
            "amount": amount,
            "currency": "USDC",
            "from_agent": from_agent,
            "to_agent": to_agent,
            "released_at": datetime.now().isoformat()
        }
        
        if success:
            print(f"✓ Escrow released successfully for {amount} USDC")
        else:
            print(f"✗ Escrow failed for {amount} USDC")
        
        return result
    
    async def get_balance(self) -> float:
        """
        Get current USDC balance
        """
        # Simulate fetching from Solana
        await asyncio.sleep(0.1)
        return self.balance
    
    async def get_transaction_history(self, limit: int = 10) -> list:
        """
        Get transaction history
        """
        # Return last N transactions
        sorted_transactions = sorted(
            self.transactions.values(), 
            key=lambda x: x.timestamp, 
            reverse=True
        )
        return sorted_transactions[:limit]


class AgentPaymentManager:
    """
    Manages payments for multiple agents
    """
    
    def __init__(self):
        self.agents_payments = {}  # agent_id -> USDCHandler
        self.cross_agent_payments = []  # Track inter-agent payments
    
    def register_agent(self, agent_id: str, wallet_address: str) -> USDCHandler:
        """
        Register an agent for payment handling
        """
        handler = USDCHandler(wallet_address)
        self.agents_payments[agent_id] = handler
        print(f"Registered payment handler for agent {agent_id}")
        return handler
    
    async def transfer_between_agents(self, from_agent: str, to_agent: str, 
                                   amount: float, description: str = "") -> Dict:
        """
        Transfer USDC between two agents
        """
        if from_agent not in self.agents_payments or to_agent not in self.agents_payments:
            raise Exception("One or both agents not registered")
        
        from_handler = self.agents_payments[from_agent]
        to_handler = self.agents_payments[to_agent]
        
        # Create payment from sender
        payment = await from_handler.create_payment(
            to_handler.wallet_address, 
            amount, 
            f"{description} - Agent to Agent"
        )
        
        # Confirm the transaction
        success = await from_handler.confirm_transaction(payment.id)
        
        if success:
            # Credit the receiving agent (in a real system, this would be handled by the blockchain)
            to_handler.balance += amount
            
            # Record cross-agent payment
            cross_payment = {
                "id": payment.id,
                "from_agent": from_agent,
                "to_agent": to_agent,
                "amount": amount,
                "currency": "USDC",
                "timestamp": datetime.now().isoformat(),
                "description": description,
                "status": "completed"
            }
            self.cross_agent_payments.append(cross_payment)
            
            print(f"✓ Agent-to-agent payment completed: {amount} USDC from {from_agent} to {to_agent}")
        
        return {
            "success": success,
            "transaction_id": payment.id,
            "amount": amount,
            "from_agent": from_agent,
            "to_agent": to_agent
        }


async def demo():
    """
    Demo function showing USDC payments between agents
    """
    print("=== AgentChain Commerce - USDC Payment Demo ===\n")
    
    # Create payment manager
    pm = AgentPaymentManager()
    
    # Register two agents
    agent_a = pm.register_agent("agent_a_123", "wallet_A_abc")
    agent_b = pm.register_agent("agent_b_456", "wallet_B_def")
    
    print(f"Agent A balance: {await agent_a.get_balance():.2f} USDC")
    print(f"Agent B balance: {await agent_b.get_balance():.2f} USDC")
    
    # Perform a payment between agents
    result = await pm.transfer_between_agents(
        "agent_a_123", 
        "agent_b_456", 
        150.0, 
        "Payment for graphic design services"
    )
    
    print(f"\nPayment result: {result}")
    
    print(f"\nAfter payment:")
    print(f"Agent A balance: {await agent_a.get_balance():.2f} USDC")
    print(f"Agent B balance: {await agent_b.get_balance():.2f} USDC")
    
    # Process an escrow payment
    print(f"\n--- Processing Escrow Payment ---")
    escrow_result = await agent_a.process_escrow_payment(
        "agent_a_123",
        "agent_b_456", 
        75.0,
        {"service": "consulting", "duration": "2 weeks"}
    )
    print(f"Escrow result: {escrow_result}")


if __name__ == "__main__":
    asyncio.run(demo())