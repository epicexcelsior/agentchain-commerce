"""
AgentChain Commerce Orchestrator
Main system that coordinates agents, payments, and reputation
"""

import asyncio
from typing import Dict, List, Optional
from datetime import datetime
import uuid
import random

from agents.basic_agent import BuyerAgent, SellerAgent, ServiceRequest, ServiceOffer
from payments.usdc_handler import AgentPaymentManager
from utils.reputation_system import AgentReputationManager, RatingType


class AgentChainOrchestrator:
    """
    Main orchestrator for the AgentChain Commerce system
    Coordinates agents, handles payments, and manages reputation
    """
    
    def __init__(self):
        self.agents = {}  # agent_id -> agent_object
        self.payment_manager = AgentPaymentManager()
        self.reputation_manager = AgentReputationManager()
        self.active_transactions = {}  # tx_id -> transaction_details
        self.marketplace_listings = []  # Available service listings
        self.transaction_history = []
        
    async def register_agent(self, agent):
        """
        Register an agent with the system
        """
        agent_id = agent.agent_id
        self.agents[agent_id] = agent
        
        # Register with payment manager
        payment_handler = self.payment_manager.register_agent(
            agent_id, 
            agent.wallet_address
        )
        
        print(f"✓ Registered agent {agent_id} ({agent.role.value})")
        return agent_id
    
    async def list_service(self, agent_id: str, service_type: str, price: float, 
                          description: str, capabilities: List[str]):
        """
        List a service for other agents to discover
        """
        if agent_id not in self.agents:
            raise Exception(f"Agent {agent_id} not registered")
        
        listing = {
            "id": str(uuid.uuid4()),
            "agent_id": agent_id,
            "service_type": service_type,
            "price": price,
            "description": description,
            "capabilities": capabilities,
            "listed_at": datetime.now(),
            "status": "active"
        }
        
        self.marketplace_listings.append(listing)
        print(f"✓ Listed service: {service_type} by {agent_id} for ${price}")
        
        return listing["id"]
    
    async def find_services(self, service_type: str, budget: float = None) -> List[Dict]:
        """
        Find services matching criteria
        """
        matching = []
        
        for listing in self.marketplace_listings:
            if (listing["service_type"].lower() == service_type.lower() and 
                listing["status"] == "active"):
                
                # Apply budget filter if provided
                if budget is None or listing["price"] <= budget:
                    # Add reputation info
                    reputation = await self.reputation_manager.reputation_system.get_reputation(
                        listing["agent_id"]
                    )
                    listing_with_rep = {**listing, "reputation_score": reputation.overall_score}
                    matching.append(listing_with_rep)
        
        # Sort by reputation score (descending) then price (ascending)
        matching.sort(key=lambda x: (-x["reputation_score"], x["price"]))
        
        return matching
    
    async def execute_trade(self, buyer_id: str, seller_id: str, service_type: str, 
                           budget: float) -> Dict:
        """
        Execute a trade between two agents
        """
        if buyer_id not in self.agents or seller_id not in self.agents:
            raise Exception("Both buyer and seller must be registered agents")
        
        buyer = self.agents[buyer_id]
        seller = self.agents[seller_id]
        
        # Create service request
        request = ServiceRequest(
            id=str(uuid.uuid4()),
            service_type=service_type,
            requirements={"budget": budget},
            budget=budget,
            deadline=datetime.now()
        )
        
        # Buyer requests service from seller
        print(f"\n🔄 Negotiating between {buyer_id} and {seller_id}")
        
        # In a real system, this would involve more complex negotiation
        # For now, we'll simulate the process
        negotiation_result = {
            "success": True,
            "final_price": min(budget, 150.0),  # Simulated negotiated price
            "terms": {
                "service_type": service_type,
                "delivery_time": 48,  # hours
                "payment_method": "usdc",
                "escrow_required": True
            }
        }
        
        # Process payment
        print(f"💳 Processing payment of ${negotiation_result['final_price']} USDC")
        
        payment_result = await self.payment_manager.transfer_between_agents(
            buyer_id, seller_id, negotiation_result["final_price"], 
            f"Payment for {service_type} service"
        )
        
        if not payment_result["success"]:
            print("❌ Payment failed!")
            return {"success": False, "error": "Payment failed"}
        
        # Process escrow payment (simulated)
        usdc_handler = self.payment_manager.agents_payments[buyer_id]
        escrow_result = await usdc_handler.process_escrow_payment(
            buyer_id, seller_id, negotiation_result["final_price"], 
            negotiation_result["terms"]
        )
        
        # Record transaction
        transaction = {
            "id": str(uuid.uuid4()),
            "buyer_id": buyer_id,
            "seller_id": seller_id,
            "service_type": service_type,
            "amount": negotiation_result["final_price"],
            "currency": "USDC",
            "terms": negotiation_result["terms"],
            "payment_result": payment_result,
            "escrow_result": escrow_result,
            "completed_at": datetime.now(),
            "status": "completed"
        }
        
        self.active_transactions[transaction["id"]] = transaction
        self.transaction_history.append(transaction)
        
        print(f"✅ Trade completed successfully! ${negotiation_result['final_price']} transferred")
        
        return {
            "success": True,
            "transaction_id": transaction["id"],
            "final_price": negotiation_result["final_price"],
            "terms": negotiation_result["terms"]
        }
    
    async def complete_transaction_and_rate(self, transaction_id: str, 
                                         buyer_ratings: Dict[RatingType, tuple],
                                         seller_ratings: Dict[RatingType, tuple]):
        """
        Complete a transaction and submit ratings
        """
        if transaction_id not in self.active_transactions:
            raise Exception("Transaction not found")
        
        transaction = self.active_transactions[transaction_id]
        
        # Submit ratings from buyer to seller
        buyer_results = await self.reputation_manager.submit_multi_rating(
            transaction["buyer_id"], transaction["seller_id"], buyer_ratings
        )
        
        # Submit ratings from seller to buyer
        seller_results = await self.reputation_manager.submit_multi_rating(
            transaction["seller_id"], transaction["buyer_id"], seller_ratings
        )
        
        # Mark transaction as completed
        transaction["status"] = "rated"
        
        print(f"📊 Ratings submitted for transaction {transaction_id}")
        print(f"   Buyer rated seller: {buyer_results}")
        print(f"   Seller rated buyer: {seller_results}")
        
        return {
            "transaction_id": transaction_id,
            "buyer_rating_results": buyer_results,
            "seller_rating_results": seller_results
        }
    
    async def get_marketplace_stats(self) -> Dict:
        """
        Get marketplace statistics
        """
        total_agents = len(self.agents)
        total_transactions = len(self.transaction_history)
        active_listings = len([l for l in self.marketplace_listings if l["status"] == "active"])
        
        # Calculate total volume
        total_volume = sum(tx["amount"] for tx in self.transaction_history)
        
        return {
            "total_agents": total_agents,
            "total_transactions": total_transactions,
            "active_listings": active_listings,
            "total_volume_usdc": round(total_volume, 2),
            "average_transaction_value": round(total_volume / total_transactions if total_transactions > 0 else 0, 2)
        }


async def demo():
    """
    Full demo of the AgentChain Commerce system
    """
    print("=== AgentChain Commerce - Full System Demo ===\n")
    
    # Create orchestrator
    orchestrator = AgentChainOrchestrator()
    
    # Create agents
    buyer_agent = BuyerAgent("buyer_agent_001", "buyer_wallet_001")
    seller_agent_1 = SellerAgent("seller_agent_001", "seller_wallet_001", "graphic_design")
    seller_agent_2 = SellerAgent("seller_agent_002", "seller_wallet_002", "web_development")
    
    # Register agents
    await orchestrator.register_agent(buyer_agent)
    await orchestrator.register_agent(seller_agent_1)
    await orchestrator.register_agent(seller_agent_2)
    
    # List services
    await orchestrator.list_service(
        "seller_agent_001", "graphic_design", 200.0, 
        "Professional logo and branding design", ["logo", "branding", "marketing"]
    )
    await orchestrator.list_service(
        "seller_agent_002", "web_development", 500.0, 
        "Custom website development", ["frontend", "backend", "responsive"]
    )
    
    # Find services
    print("\n🔍 Finding graphic design services...")
    services = await orchestrator.find_services("graphic_design", budget=300.0)
    print(f"Found {len(services)} services:")
    for service in services:
        print(f"  - {service['service_type']}: ${service['price']} by {service['agent_id']} "
              f"(Reputation: {service['reputation_score']}/5.0)")
    
    # Execute a trade
    print("\n🛒 Executing trade...")
    trade_result = await orchestrator.execute_trade(
        "buyer_agent_001", "seller_agent_001", "graphic_design", 250.0
    )
    
    if trade_result["success"]:
        print(f"\n🎉 Trade completed! Transaction ID: {trade_result['transaction_id']}")
        
        # Complete transaction and rate
        print("\n⭐ Rating transaction...")
        rating_result = await orchestrator.complete_transaction_and_rate(
            trade_result["transaction_id"],
            # Buyer rates seller
            {
                RatingType.QUALITY: (4.5, "Great design work!"),
                RatingType.RELIABILITY: (5.0, "Delivered on time"),
                RatingType.COMMUNICATION: (4.0, "Good communication")
            },
            # Seller rates buyer
            {
                RatingType.RELIABILITY: (4.5, "Good client, clear requirements"),
                RatingType.COMMUNICATION: (4.0, "Decent communication"),
                RatingType.VALUE: (4.5, "Fair payment")
            }
        )
        
        # Check final reputations
        print("\n🏆 Final Reputation Scores:")
        buyer_rep = await orchestrator.reputation_manager.reputation_system.get_reputation("buyer_agent_001")
        seller_rep = await orchestrator.reputation_manager.reputation_system.get_reputation("seller_agent_001")
        
        print(f"  Buyer: {buyer_rep.overall_score}/5.0 (Total ratings: {buyer_rep.total_ratings})")
        print(f"  Seller: {seller_rep.overall_score}/5.0 (Total ratings: {seller_rep.total_ratings})")
    
    # Show marketplace stats
    print("\n📊 Marketplace Statistics:")
    stats = await orchestrator.get_marketplace_stats()
    for key, value in stats.items():
        print(f"  {key}: {value}")


if __name__ == "__main__":
    asyncio.run(demo())