// AgentChain Commerce - Agent Registry Smart Contract
// Manages agent registration, reputation, and capabilities

use anchor_lang::prelude::*;

declare_id!("AgRg1111111111111111111111111111111111111111");

#[program]
pub mod agent_registry {
    use super::*;

    /// Register a new agent on the network
    pub fn register_agent(
        ctx: Context<RegisterAgent>,
        name: String,
        endpoint: String,
        capabilities: Vec<String>,
    ) -> Result<()> {
        require!(name.len() <= 64, AgentError::NameTooLong);
        require!(endpoint.len() <= 256, AgentError::EndpointTooLong);
        require!(capabilities.len() <= 10, AgentError::TooManyCapabilities);

        let agent = &mut ctx.accounts.agent;
        let clock = Clock::get()?;

        agent.owner = ctx.accounts.owner.key();
        agent.name = name;
        agent.endpoint = endpoint;
        agent.capabilities = capabilities;
        agent.reputation_score = 500; // Start at neutral (0-1000 scale)
        agent.total_tasks = 0;
        agent.successful_tasks = 0;
        agent.failed_tasks = 0;
        agent.total_volume_usdc = 0;
        agent.is_active = true;
        agent.created_at = clock.unix_timestamp;
        agent.last_active = clock.unix_timestamp;
        agent.bump = ctx.bumps.agent;

        emit!(AgentRegistered {
            agent: agent.key(),
            owner: agent.owner,
            name: agent.name.clone(),
            timestamp: clock.unix_timestamp,
        });

        Ok(())
    }

    /// Update agent profile
    pub fn update_agent(
        ctx: Context<UpdateAgent>,
        endpoint: Option<String>,
        capabilities: Option<Vec<String>>,
    ) -> Result<()> {
        let agent = &mut ctx.accounts.agent;
        let clock = Clock::get()?;

        if let Some(ep) = endpoint {
            require!(ep.len() <= 256, AgentError::EndpointTooLong);
            agent.endpoint = ep;
        }

        if let Some(caps) = capabilities {
            require!(caps.len() <= 10, AgentError::TooManyCapabilities);
            agent.capabilities = caps;
        }

        agent.last_active = clock.unix_timestamp;

        Ok(())
    }

    /// Record task completion and update reputation
    pub fn record_task_completion(
        ctx: Context<RecordTaskCompletion>,
        success: bool,
        volume_usdc: u64,
        rating: u8, // 1-5 stars
    ) -> Result<()> {
        require!(rating >= 1 && rating <= 5, AgentError::InvalidRating);

        let agent = &mut ctx.accounts.agent;
        let clock = Clock::get()?;

        agent.total_tasks += 1;
        agent.total_volume_usdc += volume_usdc;

        if success {
            agent.successful_tasks += 1;
            // Increase reputation based on rating
            let reputation_boost = match rating {
                5 => 20,
                4 => 10,
                3 => 5,
                2 => 0,
                1 => 0,
                _ => 0,
            };
            agent.reputation_score = std::cmp::min(1000, agent.reputation_score + reputation_boost);
        } else {
            agent.failed_tasks += 1;
            // Decrease reputation for failures
            let reputation_penalty = match rating {
                1 => 30,
                2 => 20,
                _ => 10,
            };
            agent.reputation_score = agent.reputation_score.saturating_sub(reputation_penalty);
        }

        agent.last_active = clock.unix_timestamp;

        emit!(TaskCompleted {
            agent: agent.key(),
            success,
            volume_usdc,
            rating,
            new_reputation: agent.reputation_score,
            timestamp: clock.unix_timestamp,
        });

        Ok(())
    }

    /// Deactivate an agent
    pub fn deactivate_agent(ctx: Context<DeactivateAgent>) -> Result<()> {
        let agent = &mut ctx.accounts.agent;
        agent.is_active = false;

        emit!(AgentDeactivated {
            agent: agent.key(),
            timestamp: Clock::get()?.unix_timestamp,
        });

        Ok(())
    }

    /// Reactivate an agent
    pub fn reactivate_agent(ctx: Context<ReactivateAgent>) -> Result<()> {
        let agent = &mut ctx.accounts.agent;
        agent.is_active = true;
        agent.last_active = Clock::get()?.unix_timestamp;

        Ok(())
    }
}

#[derive(Accounts)]
#[instruction(name: String)]
pub struct RegisterAgent<'info> {
    #[account(mut)]
    pub owner: Signer<'info>,

    #[account(
        init,
        payer = owner,
        space = 8 + Agent::SPACE,
        seeds = [b"agent", owner.key().as_ref(), name.as_bytes()],
        bump
    )]
    pub agent: Account<'info, Agent>,

    pub system_program: Program<'info, System>,
}

#[derive(Accounts)]
pub struct UpdateAgent<'info> {
    #[account(mut)]
    pub owner: Signer<'info>,

    #[account(
        mut,
        has_one = owner,
        seeds = [b"agent", owner.key().as_ref(), agent.name.as_bytes()],
        bump = agent.bump
    )]
    pub agent: Account<'info, Agent>,
}

#[derive(Accounts)]
pub struct RecordTaskCompletion<'info> {
    /// The escrow authority that can record completions
    pub authority: Signer<'info>,

    #[account(mut)]
    pub agent: Account<'info, Agent>,
}

#[derive(Accounts)]
pub struct DeactivateAgent<'info> {
    #[account(mut)]
    pub owner: Signer<'info>,

    #[account(
        mut,
        has_one = owner,
        seeds = [b"agent", owner.key().as_ref(), agent.name.as_bytes()],
        bump = agent.bump
    )]
    pub agent: Account<'info, Agent>,
}

#[derive(Accounts)]
pub struct ReactivateAgent<'info> {
    #[account(mut)]
    pub owner: Signer<'info>,

    #[account(
        mut,
        has_one = owner,
        seeds = [b"agent", owner.key().as_ref(), agent.name.as_bytes()],
        bump = agent.bump
    )]
    pub agent: Account<'info, Agent>,
}

#[account]
pub struct Agent {
    pub owner: Pubkey,
    pub name: String,
    pub endpoint: String,
    pub capabilities: Vec<String>,
    pub reputation_score: u16,
    pub total_tasks: u64,
    pub successful_tasks: u64,
    pub failed_tasks: u64,
    pub total_volume_usdc: u64,
    pub is_active: bool,
    pub created_at: i64,
    pub last_active: i64,
    pub bump: u8,
}

impl Agent {
    pub const SPACE: usize = 32 + // owner
        (4 + 64) + // name (String with max 64 chars)
        (4 + 256) + // endpoint (String with max 256 chars)
        (4 + 10 * 32) + // capabilities (Vec<String> with max 10 items)
        2 + // reputation_score
        8 + // total_tasks
        8 + // successful_tasks
        8 + // failed_tasks
        8 + // total_volume_usdc
        1 + // is_active
        8 + // created_at
        8 + // last_active
        1; // bump
}

#[error_code]
pub enum AgentError {
    #[msg("Agent name must be 64 characters or less")]
    NameTooLong,
    #[msg("Endpoint must be 256 characters or less")]
    EndpointTooLong,
    #[msg("Maximum 10 capabilities allowed")]
    TooManyCapabilities,
    #[msg("Rating must be between 1 and 5")]
    InvalidRating,
}

#[event]
pub struct AgentRegistered {
    pub agent: Pubkey,
    pub owner: Pubkey,
    pub name: String,
    pub timestamp: i64,
}

#[event]
pub struct TaskCompleted {
    pub agent: Pubkey,
    pub success: bool,
    pub volume_usdc: u64,
    pub rating: u8,
    pub new_reputation: u16,
    pub timestamp: i64,
}

#[event]
pub struct AgentDeactivated {
    pub agent: Pubkey,
    pub timestamp: i64,
}
