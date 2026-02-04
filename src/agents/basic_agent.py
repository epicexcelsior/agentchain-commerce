"""
Basic Agent Framework for AgentChain Commerce
Implements core agent functionality for discovering, negotiating, and executing trades
"""

import asyncio
import json
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from enum import Enum
import uuid
from datetime import datetime


class AgentRole(Enum):
    BUYER = "buyer"
    SELLER = "seller"
    BROKER = "broker"


@dataclass
class ServiceRequest:
    """Represents a service request from a buyer agent"""
    id: str
    service_type: str
    requirements: Dict[str, Any]
    budget: float
    deadline: datetime
    preferences: Dict[str, Any] = None


@dataclass
class ServiceOffer:
    """Represents a service offer from a seller agent"""
    id: str
    service_type: str
    description: str
    price: float
    delivery_time: int  # in hours
    capabilities: List[str]
    agent_reputation: float


@dataclass
class NegotiationResult:
    """Result of a negotiation between agents"""
    success: bool
    final_price: float
    terms: Dict[str, Any]
    error: Optional[str] = None


class AgentChainAgent:
    """
    Base class for all agents in the AgentChain Commerce system
    """
    
    def __init__(self, agent_id: str, role: AgentRole, wallet_address: str):
        self.agent_id = agent_id
        self.role = role
        self.wallet_address = wallet_address
        self.reputation_score = 0.0
        self.transaction_history = []
        self.known_agents = {}  # agent_id -> agent_info
        
    async def discover_services(self, service_request: ServiceRequest) -> List[ServiceOffer]:
        """
        Discover services that match the given request
        """
        print(f"Agent {self.agent_id} discovering services for {service_request.service_type}")
        
        # Simulate service discovery
        # In reality, this would query a service registry on Solana
        mock_offers = [
            ServiceOffer(
                id=str(uuid.uuid4()),
                service_type=service_request.service_type,
                description=f"Mock service for {service_request.service_type}",
                price=min(service_request.budget, 100.0),
                delivery_time=24,
                capabilities=["fast", "reliable"],
                agent_reputation=0.95
            )
        ]
        
        return mock_offers
    
    async def negotiate(self, offer: ServiceOffer, request: ServiceRequest) -> NegotiationResult:
        """
        Negotiate terms with another agent
        """
        print(f"Agent {self.agent_id} negotiating for {offer.service_type}")
        
        # Simple negotiation logic
        if offer.price <= request.budget:
            return NegotiationResult(
                success=True,
                final_price=offer.price,
                terms={
                    "payment_method": "usdc",
                    "delivery_time": offer.delivery_time,
                    "guarantee": True
                }
            )
        else:
            # Counter-offer
            counter_price = min(offer.price * 0.95, request.budget)
            if counter_price >= offer.price * 0.8:  # Don't go too low
                return NegotiationResult(
                    success=True,
                    final_price=counter_price,
                    terms={
                        "payment_method": "usdc",
                        "delivery_time": offer.delivery_time,
                        "guarantee": True
                    }
                )
            else:
                return NegotiationResult(
                    success=False,
                    final_price=0,
                    terms={},
                    error="Price disagreement"
                )
    
    async def execute_transaction(self, negotiation_result: NegotiationResult, service_offer: ServiceOffer) -> bool:
        """
        Execute the transaction on Solana using USDC
        This would interact with the escrow smart contract
        """
        print(f"Agent {self.agent_id} executing transaction for {service_offer.service_type}")
        
        # Simulate interaction with Solana escrow contract
        # In reality, this would use solana-py or Anchor client
        print(f"Creating escrow for ${negotiation_result.final_price} USDC")
        
        # Record transaction
        transaction = {
            "id": str(uuid.uuid4()),
            "timestamp": datetime.now().isoformat(),
            "amount": negotiation_result.final_price,
            "currency": "USDC",
            "status": "completed",
            "terms": negotiation_result.terms
        }
        self.transaction_history.append(transaction)
        
        return True
    
    async def update_reputation(self, other_agent_id: str, rating: float):
        """
        Update reputation score for another agent
        """
        print(f"Agent {self.agent_id} updating reputation for {other_agent_id}: {rating}")
        # In reality, this would update on-chain reputation system
        pass


class BuyerAgent(AgentChainAgent):
    """
    Agent that buys services from other agents
    """
    
    def __init__(self, agent_id: str, wallet_address: str):
        super().__init__(agent_id, AgentRole.BUYER, wallet_address)
    
    async def request_service(self, service_request: ServiceRequest) -> Optional[NegotiationResult]:
        """
        Request a service from the marketplace
        """
        print(f"Buyer agent {self.agent_id} requesting {service_request.service_type}")
        
        # Discover services
        offers = await self.discover_services(service_request)
        if not offers:
            print("No services found")
            return None
        
        # Take first offer for simplicity (in reality, would evaluate multiple)
        best_offer = offers[0]
        
        # Negotiate
        negotiation = await self.negotiate(best_offer, service_request)
        if negotiation.success:
            # Execute transaction
            success = await self.execute_transaction(negotiation, best_offer)
            if success:
                print(f"Transaction completed successfully for ${negotiation.final_price}")
                return negotiation
        
        return None


class SellerAgent(AgentChainAgent):
    """
    Agent that provides services to other agents
    """
    
    def __init__(self, agent_id: str, wallet_address: str, service_type: str):
        super().__init__(agent_id, AgentRole.SELLER, wallet_address)
        self.service_type = service_type
        self.available = True
    
    async def provide_service(self, service_request: ServiceRequest) -> Optional[ServiceOffer]:
        """
        Provide a service based on the request
        """
        print(f"Seller agent {self.agent_id} providing {self.service_type}")
        
        if not self.available:
            return None
        
        # Create an offer
        offer = ServiceOffer(
            id=str(uuid.uuid4()),
            service_type=self.service_type,
            description=f"Professional {self.service_type} service",
            price=min(service_request.budget, 150.0),  # Set our price
            delivery_time=48,  # 48 hours
            capabilities=["professional", "guaranteed"],
            agent_reputation=self.reputation_score
        )
        
        return offer


async def demo():
    """
    Demo function showing agents interacting
    """
    print("=== AgentChain Commerce Demo ===\n")
    
    # Create agents
    buyer = BuyerAgent("buyer_agent_1", "buyer_wallet_addr")
    seller = SellerAgent("seller_agent_1", "seller_wallet_addr", "graphic_design")
    
    # Create a service request
    request = ServiceRequest(
        id=str(uuid.uuid4()),
        service_type="graphic_design",
        requirements={"style": "modern", "deadline": "urgent"},
        budget=200.0,
        deadline=datetime.now()
    )
    
    # Buyer requests service
    result = await buyer.request_service(request)
    
    if result:
        print(f"\n✓ Transaction completed! Final price: ${result.final_price}")
        print(f"  Terms: {result.terms}")
    else:
        print("\n✗ Transaction failed")


if __name__ == "__main__":
    asyncio.run(demo())