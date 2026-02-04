"""
Reputation System for AgentChain Commerce
Manages trust scores and reputation for agents
"""

import asyncio
import json
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import uuid
from datetime import datetime, timedelta
from statistics import mean


class RatingType(Enum):
    QUALITY = "quality"
    RELIABILITY = "reliability"
    COMMUNICATION = "communication"
    VALUE = "value"


@dataclass
class Rating:
    id: str
    from_agent: str
    to_agent: str
    rating_type: RatingType
    score: float  # 1.0 to 5.0
    comment: str
    timestamp: datetime
    transaction_id: Optional[str] = None


@dataclass
class ReputationScore:
    overall_score: float  # 0.0 to 5.0
    total_ratings: int
    quality_score: float
    reliability_score: float
    communication_score: float
    value_score: float
    last_updated: datetime
    rating_breakdown: Dict[RatingType, List[float]]


class ReputationSystem:
    """
    Manages reputation and trust scores for agents in the marketplace
    """
    
    def __init__(self):
        self.ratings = []  # List of all ratings
        self.agent_reputations = {}  # agent_id -> ReputationScore
        self.rating_weights = {
            RatingType.QUALITY: 0.3,
            RatingType.RELIABILITY: 0.3,
            RatingType.COMMUNICATION: 0.2,
            RatingType.VALUE: 0.2
        }
    
    def calculate_overall_score(self, agent_id: str) -> ReputationScore:
        """
        Calculate overall reputation score for an agent
        """
        # Get all ratings for this agent
        agent_ratings = [r for r in self.ratings if r.to_agent == agent_id]
        
        if not agent_ratings:
            # New agent with no ratings
            return ReputationScore(
                overall_score=3.0,  # Neutral starting score
                total_ratings=0,
                quality_score=3.0,
                reliability_score=3.0,
                communication_score=3.0,
                value_score=3.0,
                last_updated=datetime.now(),
                rating_breakdown={t: [] for t in RatingType}
            )
        
        # Group ratings by type
        rating_breakdown = {t: [] for t in RatingType}
        for rating in agent_ratings:
            rating_breakdown[rating.rating_type].append(rating.score)
        
        # Calculate scores for each type
        quality_scores = rating_breakdown[RatingType.QUALITY]
        reliability_scores = rating_breakdown[RatingType.RELIABILITY]
        communication_scores = rating_breakdown[RatingType.COMMUNICATION]
        value_scores = rating_breakdown[RatingType.VALUE]
        
        quality_score = mean(quality_scores) if quality_scores else 3.0
        reliability_score = mean(reliability_scores) if reliability_scores else 3.0
        communication_score = mean(communication_scores) if communication_scores else 3.0
        value_score = mean(value_scores) if value_scores else 3.0
        
        # Calculate weighted overall score
        overall_score = (
            quality_score * self.rating_weights[RatingType.QUALITY] +
            reliability_score * self.rating_weights[RatingType.RELIABILITY] +
            communication_score * self.rating_weights[RatingType.COMMUNICATION] +
            value_score * self.rating_weights[RatingType.VALUE]
        )
        
        # Adjust for number of ratings (more ratings = more reliable score)
        num_ratings = len(agent_ratings)
        if num_ratings < 3:
            # New agents have less reliable scores
            overall_score = overall_score * 0.8 + 3.0 * 0.2  # Regress toward mean
        elif num_ratings > 50:
            # Mature agents get slight boost for consistency
            overall_score = min(overall_score * 1.05, 5.0)
        
        return ReputationScore(
            overall_score=round(overall_score, 2),
            total_ratings=num_ratings,
            quality_score=round(quality_score, 2),
            reliability_score=round(reliability_score, 2),
            communication_score=round(communication_score, 2),
            value_score=round(value_score, 2),
            last_updated=datetime.now(),
            rating_breakdown=rating_breakdown
        )
    
    async def submit_rating(self, from_agent: str, to_agent: str, rating_type: RatingType, 
                          score: float, comment: str = "", transaction_id: Optional[str] = None) -> str:
        """
        Submit a rating for an agent
        """
        if not 1.0 <= score <= 5.0:
            raise ValueError("Score must be between 1.0 and 5.0")
        
        rating_id = str(uuid.uuid4())
        rating = Rating(
            id=rating_id,
            from_agent=from_agent,
            to_agent=to_agent,
            rating_type=rating_type,
            score=score,
            comment=comment,
            timestamp=datetime.now(),
            transaction_id=transaction_id
        )
        
        self.ratings.append(rating)
        
        # Update reputation for the rated agent
        self.agent_reputations[to_agent] = self.calculate_overall_score(to_agent)
        
        print(f"Rating submitted: {from_agent} rated {to_agent} ({rating_type.value}) {score}/5.0")
        
        return rating_id
    
    async def get_reputation(self, agent_id: str) -> ReputationScore:
        """
        Get reputation score for an agent
        """
        if agent_id not in self.agent_reputations:
            self.agent_reputations[agent_id] = self.calculate_overall_score(agent_id)
        
        return self.agent_reputations[agent_id]
    
    async def get_top_agents(self, rating_type: Optional[RatingType] = None, limit: int = 10) -> List[Tuple[str, float]]:
        """
        Get top-rated agents
        """
        # Calculate reputations for all agents
        all_agents = set(r.to_agent for r in self.ratings)
        
        scores = []
        for agent_id in all_agents:
            rep = await self.get_reputation(agent_id)
            if rating_type:
                if rating_type == RatingType.QUALITY:
                    score = rep.quality_score
                elif rating_type == RatingType.RELIABILITY:
                    score = rep.reliability_score
                elif rating_type == RatingType.COMMUNICATION:
                    score = rep.communication_score
                elif rating_type == RatingType.VALUE:
                    score = rep.value_score
                else:
                    score = rep.overall_score
            else:
                score = rep.overall_score
            
            scores.append((agent_id, score))
        
        # Sort by score descending
        scores.sort(key=lambda x: x[1], reverse=True)
        
        return scores[:limit]
    
    async def get_recent_ratings(self, agent_id: str, limit: int = 10) -> List[Rating]:
        """
        Get recent ratings for an agent
        """
        agent_ratings = [r for r in self.ratings if r.to_agent == agent_id]
        agent_ratings.sort(key=lambda r: r.timestamp, reverse=True)
        return agent_ratings[:limit]


class AgentReputationManager:
    """
    Higher-level manager for agent reputation interactions
    """
    
    def __init__(self):
        self.reputation_system = ReputationSystem()
        self.trust_thresholds = {
            "high_trust": 4.0,
            "medium_trust": 3.0,
            "low_trust": 2.0
        }
    
    async def evaluate_trust_level(self, agent_id: str) -> str:
        """
        Evaluate trust level for an agent
        """
        rep = await self.reputation_system.get_reputation(agent_id)
        score = rep.overall_score
        
        if score >= self.trust_thresholds["high_trust"]:
            return "high"
        elif score >= self.trust_thresholds["medium_trust"]:
            return "medium"
        else:
            return "low"
    
    async def submit_multi_rating(self, from_agent: str, to_agent: str, ratings: Dict[RatingType, Tuple[float, str]]) -> Dict[str, str]:
        """
        Submit multiple ratings at once (quality, reliability, etc.)
        """
        results = {}
        
        for rating_type, (score, comment) in ratings.items():
            rating_id = await self.reputation_system.submit_rating(
                from_agent, to_agent, rating_type, score, comment
            )
            results[rating_type.value] = rating_id
        
        return results
    
    async def get_compatibility_score(self, agent_a: str, agent_b: str) -> float:
        """
        Calculate compatibility between two agents based on reputation
        """
        rep_a = await self.reputation_system.get_reputation(agent_a)
        rep_b = await self.reputation_system.get_reputation(agent_b)
        
        # Compatibility based on reliability and communication scores
        compatibility = (rep_a.reliability_score * 0.5 + rep_a.communication_score * 0.5 +
                        rep_b.reliability_score * 0.5 + rep_b.communication_score * 0.5) / 2.0
        
        return round(compatibility, 2)


async def demo():
    """
    Demo function showing reputation system in action
    """
    print("=== AgentChain Commerce - Reputation System Demo ===\n")
    
    # Create reputation manager
    rep_manager = AgentReputationManager()
    
    # Simulate some ratings between agents
    print("Submitting sample ratings...")
    
    # Agent A rates Agent B
    await rep_manager.reputation_system.submit_rating(
        "agent_a_123", "agent_b_456", RatingType.QUALITY, 4.5, "Great work quality!"
    )
    await rep_manager.reputation_system.submit_rating(
        "agent_a_123", "agent_b_456", RatingType.RELIABILITY, 4.0, "Delivered on time"
    )
    await rep_manager.reputation_system.submit_rating(
        "agent_a_123", "agent_b_456", RatingType.COMMUNICATION, 5.0, "Excellent communication"
    )
    
    # Agent C rates Agent B
    await rep_manager.reputation_system.submit_rating(
        "agent_c_789", "agent_b_456", RatingType.QUALITY, 4.0, "Good quality"
    )
    await rep_manager.reputation_system.submit_rating(
        "agent_c_789", "agent_b_456", RatingType.VALUE, 4.5, "Good value for money"
    )
    
    # Agent B rates Agent A
    await rep_manager.reputation_system.submit_rating(
        "agent_b_456", "agent_a_123", RatingType.RELIABILITY, 3.5, "Okay, but late once"
    )
    await rep_manager.reputation_system.submit_rating(
        "agent_b_456", "agent_a_123", RatingType.COMMUNICATION, 4.0, "Clear communication"
    )
    
    # Get reputation scores
    print("\n--- Reputation Scores ---")
    rep_b = await rep_manager.reputation_system.get_reputation("agent_b_456")
    print(f"Agent B reputation: {rep_b.overall_score}/5.0 (Total ratings: {rep_b.total_ratings})")
    print(f"  Quality: {rep_b.quality_score}, Reliability: {rep_b.reliability_score}")
    print(f"  Communication: {rep_b.communication_score}, Value: {rep_b.value_score}")
    
    rep_a = await rep_manager.reputation_system.get_reputation("agent_a_123")
    print(f"Agent A reputation: {rep_a.overall_score}/5.0 (Total ratings: {rep_a.total_ratings})")
    print(f"  Quality: {rep_a.quality_score}, Reliability: {rep_a.reliability_score}")
    print(f"  Communication: {rep_a.communication_score}, Value: {rep_a.value_score}")
    
    # Get trust levels
    trust_b = await rep_manager.evaluate_trust_level("agent_b_456")
    trust_a = await rep_manager.evaluate_trust_level("agent_a_123")
    print(f"\nTrust levels: Agent B = {trust_b}, Agent A = {trust_a}")
    
    # Get top agents
    top_agents = await rep_manager.reputation_system.get_top_agents(limit=5)
    print(f"\nTop agents: {top_agents}")
    
    # Calculate compatibility
    compat_score = await rep_manager.get_compatibility_score("agent_a_123", "agent_b_456")
    print(f"\nCompatibility between Agent A and B: {compat_score}/5.0")


if __name__ == "__main__":
    asyncio.run(demo())