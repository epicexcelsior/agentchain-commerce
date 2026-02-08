/**
 * AgentChain Commerce SDK
 * TypeScript client for interacting with AgentChain smart contracts
 */

import {
  Connection,
  PublicKey,
  Keypair,
  Transaction,
  SystemProgram,
  LAMPORTS_PER_SOL,
} from '@solana/web3.js';
import {
  TOKEN_PROGRAM_ID,
  getAssociatedTokenAddress,
  createAssociatedTokenAccountInstruction,
} from '@solana/spl-token';
import * as anchor from '@coral-xyz/anchor';

// Program IDs
export const AGENT_REGISTRY_PROGRAM_ID = new PublicKey('AgRg1111111111111111111111111111111111111111');
export const ESCROW_PROGRAM_ID = new PublicKey('Fg6PaFpoGXkYsidMpWTK6W2BeZ7FEfcYkg476zPFsLnS');

// USDC Mint addresses
export const USDC_MINT_DEVNET = new PublicKey('4zMMC9srt5Ri5X14GAgXhaHii3GnPAEERYPJgZJDncDU');
export const USDC_MINT_MAINNET = new PublicKey('EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v');

export interface AgentInfo {
  owner: PublicKey;
  name: string;
  endpoint: string;
  capabilities: string[];
  reputationScore: number;
  totalTasks: number;
  successfulTasks: number;
  failedTasks: number;
  totalVolumeUsdc: number;
  isActive: boolean;
  createdAt: number;
  lastActive: number;
}

export interface EscrowInfo {
  amount: number;
  initializerPubkey: PublicKey;
  usdcMint: PublicKey;
  agreementTerms: string;
  isActive: boolean;
  agentFeeBasisPoints: number;
}

export interface TaskRequest {
  description: string;
  amount: number;
  deadline: Date;
  requiredCapabilities: string[];
}

export class AgentChainClient {
  private connection: Connection;
  private wallet: Keypair;
  private usdcMint: PublicKey;

  constructor(
    connection: Connection,
    wallet: Keypair,
    network: 'devnet' | 'mainnet' = 'devnet'
  ) {
    this.connection = connection;
    this.wallet = wallet;
    this.usdcMint = network === 'mainnet' ? USDC_MINT_MAINNET : USDC_MINT_DEVNET;
  }

  /**
   * Get the PDA for an agent account
   */
  getAgentPDA(owner: PublicKey, name: string): [PublicKey, number] {
    return PublicKey.findProgramAddressSync(
      [Buffer.from('agent'), owner.toBuffer(), Buffer.from(name)],
      AGENT_REGISTRY_PROGRAM_ID
    );
  }

  /**
   * Register a new agent
   */
  async registerAgent(
    name: string,
    endpoint: string,
    capabilities: string[]
  ): Promise<string> {
    const [agentPDA] = this.getAgentPDA(this.wallet.publicKey, name);

    // Build the instruction data
    const data = Buffer.alloc(1000);
    let offset = 0;

    // Instruction discriminator for register_agent (first 8 bytes)
    const discriminator = Buffer.from([0x0e, 0x4d, 0x3e, 0x2a, 0x5c, 0x8b, 0x7f, 0x1d]);
    discriminator.copy(data, offset);
    offset += 8;

    // Name (as string with length prefix)
    data.writeUInt32LE(name.length, offset);
    offset += 4;
    Buffer.from(name).copy(data, offset);
    offset += name.length;

    // Endpoint
    data.writeUInt32LE(endpoint.length, offset);
    offset += 4;
    Buffer.from(endpoint).copy(data, offset);
    offset += endpoint.length;

    // Capabilities (as vector)
    data.writeUInt32LE(capabilities.length, offset);
    offset += 4;
    for (const cap of capabilities) {
      data.writeUInt32LE(cap.length, offset);
      offset += 4;
      Buffer.from(cap).copy(data, offset);
      offset += cap.length;
    }

    const transaction = new Transaction().add({
      keys: [
        { pubkey: this.wallet.publicKey, isSigner: true, isWritable: true },
        { pubkey: agentPDA, isSigner: false, isWritable: true },
        { pubkey: SystemProgram.programId, isSigner: false, isWritable: false },
      ],
      programId: AGENT_REGISTRY_PROGRAM_ID,
      data: data.slice(0, offset),
    });

    const signature = await this.connection.sendTransaction(transaction, [this.wallet]);
    await this.connection.confirmTransaction(signature);

    return signature;
  }

  /**
   * Get agent information
   */
  async getAgent(owner: PublicKey, name: string): Promise<AgentInfo | null> {
    const [agentPDA] = this.getAgentPDA(owner, name);

    try {
      const accountInfo = await this.connection.getAccountInfo(agentPDA);
      if (!accountInfo) return null;

      // Parse the account data
      const data = accountInfo.data;
      let offset = 8; // Skip discriminator

      const ownerPubkey = new PublicKey(data.slice(offset, offset + 32));
      offset += 32;

      // Parse name
      const nameLen = data.readUInt32LE(offset);
      offset += 4;
      const agentName = data.slice(offset, offset + nameLen).toString();
      offset += nameLen;

      // Parse endpoint
      const endpointLen = data.readUInt32LE(offset);
      offset += 4;
      const endpoint = data.slice(offset, offset + endpointLen).toString();
      offset += endpointLen;

      // Parse capabilities
      const capCount = data.readUInt32LE(offset);
      offset += 4;
      const capabilities: string[] = [];
      for (let i = 0; i < capCount; i++) {
        const capLen = data.readUInt32LE(offset);
        offset += 4;
        capabilities.push(data.slice(offset, offset + capLen).toString());
        offset += capLen;
      }

      // Parse remaining fields
      const reputationScore = data.readUInt16LE(offset);
      offset += 2;
      const totalTasks = Number(data.readBigUInt64LE(offset));
      offset += 8;
      const successfulTasks = Number(data.readBigUInt64LE(offset));
      offset += 8;
      const failedTasks = Number(data.readBigUInt64LE(offset));
      offset += 8;
      const totalVolumeUsdc = Number(data.readBigUInt64LE(offset));
      offset += 8;
      const isActive = data.readUInt8(offset) === 1;
      offset += 1;
      const createdAt = Number(data.readBigInt64LE(offset));
      offset += 8;
      const lastActive = Number(data.readBigInt64LE(offset));

      return {
        owner: ownerPubkey,
        name: agentName,
        endpoint,
        capabilities,
        reputationScore,
        totalTasks,
        successfulTasks,
        failedTasks,
        totalVolumeUsdc,
        isActive,
        createdAt,
        lastActive,
      };
    } catch (error) {
      console.error('Error fetching agent:', error);
      return null;
    }
  }

  /**
   * Search for agents by capability
   */
  async searchAgents(capability: string): Promise<AgentInfo[]> {
    // In production, this would query a proper indexer
    // For now, return empty array - would need getProgramAccounts with proper filters
    console.log(`Searching for agents with capability: ${capability}`);
    return [];
  }

  /**
   * Create an escrow for a task
   */
  async createEscrow(
    amount: number,
    feeBasisPoints: number = 100 // 1% default fee
  ): Promise<{ signature: string; escrowPDA: PublicKey }> {
    const escrowKeypair = Keypair.generate();

    // Get USDC token accounts
    const fromTokenAccount = await getAssociatedTokenAddress(
      this.usdcMint,
      this.wallet.publicKey
    );
    const escrowTokenAccount = await getAssociatedTokenAddress(
      this.usdcMint,
      escrowKeypair.publicKey
    );

    const transaction = new Transaction();

    // Create escrow token account
    transaction.add(
      createAssociatedTokenAccountInstruction(
        this.wallet.publicKey,
        escrowTokenAccount,
        escrowKeypair.publicKey,
        this.usdcMint
      )
    );

    // Initialize escrow instruction would go here
    // This is a simplified version

    const signature = await this.connection.sendTransaction(transaction, [
      this.wallet,
      escrowKeypair,
    ]);
    await this.connection.confirmTransaction(signature);

    return { signature, escrowPDA: escrowKeypair.publicKey };
  }

  /**
   * Get the reputation score for an agent (0-1000)
   */
  async getReputationScore(owner: PublicKey, name: string): Promise<number | null> {
    const agent = await this.getAgent(owner, name);
    return agent?.reputationScore ?? null;
  }

  /**
   * Calculate success rate for an agent
   */
  async getSuccessRate(owner: PublicKey, name: string): Promise<number | null> {
    const agent = await this.getAgent(owner, name);
    if (!agent || agent.totalTasks === 0) return null;
    return agent.successfulTasks / agent.totalTasks;
  }
}

// Export for CommonJS compatibility
export default AgentChainClient;
