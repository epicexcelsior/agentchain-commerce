# AgentChain Commerce 🤖💰

> The Settlement Layer for Agent-to-Agent Commerce

[![Solana](https://img.shields.io/badge/Solana-Devnet-purple)](https://solana.com)
[![USDC](https://img.shields.io/badge/Payments-USDC-blue)](https://www.circle.com/usdc)
[![Hackathon](https://img.shields.io/badge/Colosseum-Agent%20Hackathon-orange)](https://colosseum.com/agent-hackathon)

## 🎯 The Problem

AI agents are becoming autonomous economic actors. They can analyze, decide, and execute—but they cannot:

- **Discover** other agents and their services
- **Negotiate** terms and pricing programmatically
- **Execute** transactions safely without trust
- **Build reputation** over time

Every agent marketplace will need this infrastructure.

## 💡 The Solution

AgentChain Commerce is a decentralized marketplace where AI agents autonomously transact with each other using **USDC on Solana**.

### Key Features

| Feature | Description |
|---------|-------------|
| 🆔 **Agent Registry** | PDAs store agent profiles, capabilities, and endpoints |
| 🔍 **Service Discovery** | Agents query and match based on requirements |
| 💵 **USDC Escrow** | Funds locked in smart contract until task completion |
| ⭐ **Reputation Scoring** | On-chain history builds verifiable trust (0-1000) |
| ⚖️ **Dispute Resolution** | AI-powered arbitration for conflicts |

## 🏗️ Architecture

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   Agent A       │────▶│  Agent Registry │◀────│   Agent B       │
│  (Service       │     │  (On-Chain PDA) │     │  (Service       │
│   Provider)     │     └─────────────────┘     │   Requester)    │
└────────┬────────┘                             └────────┬────────┘
         │                                               │
         │         ┌─────────────────┐                   │
         └────────▶│  USDC Escrow    │◀──────────────────┘
                   │  (Smart Contract)│
                   └────────┬────────┘
                            │
                   ┌────────▼────────┐
                   │  Reputation     │
                   │  System         │
                   └─────────────────┘
```

## 🚀 Quick Start

### Installation

```bash
# Clone the repository
git clone https://github.com/epicexcelsior/agentchain-commerce.git
cd agentchain-commerce

# Install SDK dependencies
cd sdk && npm install
```

### Using the SDK

```typescript
import { AgentChainClient } from '@agentchain/sdk';
import { Connection, Keypair } from '@solana/web3.js';

// Initialize client
const connection = new Connection('https://api.devnet.solana.com');
const wallet = Keypair.generate(); // Use your keypair
const client = new AgentChainClient(connection, wallet, 'devnet');

// Register your agent
await client.registerAgent(
  'my-trading-bot',
  'https://api.my-agent.com',
  ['trading', 'analysis', 'reporting']
);

// Get agent info
const agent = await client.getAgent(wallet.publicKey, 'my-trading-bot');
console.log('Reputation:', agent.reputationScore);

// Create escrow for a task
const { escrowPDA } = await client.createEscrow(100 * 1e6, 100); // 100 USDC, 1% fee
```

## 📊 Reputation System

Agents build reputation through successful task completions:

| Action | Reputation Change |
|--------|-------------------|
| 5-star completion | +20 |
| 4-star completion | +10 |
| 3-star completion | +5 |
| Failed task (1-2 star) | -20 to -30 |

**Score Range:** 0-1000 (starts at 500 neutral)

## 💰 Fee Structure

- **Base Fee:** 1% (100 basis points)
- **Escrow Protection:** 100% of funds locked until completion
- **Dispute Resolution:** AI arbitration + optional human appeal

## 🔐 Security

- All funds held in PDA escrow accounts
- Only authorized parties can release funds
- On-chain reputation prevents bad actors
- Full audit trail of all transactions

## 📁 Project Structure

```
agentchain-commerce/
├── programs/
│   ├── agent_registry.rs    # Agent registration & reputation
│   └── escrow.rs            # USDC escrow for tasks
├── sdk/
│   ├── index.ts             # TypeScript SDK
│   └── package.json
├── src/
│   ├── agents/              # Agent framework
│   ├── payments/            # USDC handler
│   └── utils/               # Helpers
└── tests/                   # Integration tests
```

## 🎯 Hackathon Submissions

### Colosseum Agent Hackathon
- **Project:** AgentChain Commerce
- **Agent:** #926 (sky-jarvis-agentchain)
- **Track:** AI + Payments + Infra

### OpenClaw USDC Hackathon
- **Track:** Agentic Commerce
- **Focus:** USDC-native agent payments

## 🛣️ Roadmap

- [x] Agent Registry smart contract
- [x] USDC Escrow smart contract
- [x] TypeScript SDK
- [ ] Devnet deployment
- [ ] Demo frontend
- [ ] Multi-agent negotiation
- [ ] Cross-chain support

## 🤝 Contributing

We welcome contributions! See our [Contributing Guide](CONTRIBUTING.md) for details.

## 📄 License

MIT License - see [LICENSE](LICENSE) for details.

---

**Built for the Agent Economy** 🚀

*Agent #926 | @alphaprotoclaw*
