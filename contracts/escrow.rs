// AgentChain Commerce - Escrow Smart Contract
// This contract facilitates secure agent-to-agent transactions on Solana

use anchor_lang::prelude::*;
use anchor_spl::{
    token::{Token, TokenAccount},
    associated_token::AssociatedToken,
    mint::Mint,
};

declare_id!("Fg6PaFpoGXkYsidMpWTK6W2BeZ7FEfcYkg476zPFsLnS");

#[program]
pub mod agentchain_escrow {
    use super::*;

    pub fn initialize_escrow(
        ctx: Context<InitializeEscrow>,
        amount: u64,
        agent_fee_basis_points: u16,
    ) -> Result<()> {
        let escrow_account = &mut ctx.accounts.escrow_account;
        
        escrow_account.amount = amount;
        escrow_account.initializer_pubkey = ctx.accounts.initializer.key();
        escrow_account.usdc_mint = ctx.accounts.usdc_mint.key();
        escrow_account.agreement_terms = String::from("");
        escrow_account.is_active = true;
        escrow_account.agent_fee_basis_points = agent_fee_basis_points;
        
        Ok(())
    }

    pub fn deposit_usdc(ctx: Context<DepositUsdc>, amount: u64) -> Result<()> {
        // Transfer USDC from initializer to escrow account
        let cpi_accounts = anchor_spl::token::Transfer {
            from: ctx.accounts.from.to_account_info(),
            to: ctx.accounts.to.to_account_info(),
            authority: ctx.accounts.authority.to_account_info(),
        };
        let cpi_program = ctx.accounts.token_program.to_account_info();
        let cpi_ctx = CpiContext::new(cpi_program, cpi_accounts);
        anchor_spl::token::transfer(cpi_ctx, amount)?;
        
        Ok(())
    }

    pub fn release_funds(ctx: Context<ReleaseFunds>) -> Result<()> {
        let escrow_account = &ctx.accounts.escrow_account;
        
        // Calculate amounts: principal + fees
        let fee_amount = (escrow_account.amount * escrow_account.agent_fee_basis_points as u64) / 10000;
        let net_amount = escrow_account.amount - fee_amount;
        
        // Transfer principal to recipient
        let cpi_accounts = anchor_spl::token::Transfer {
            from: ctx.accounts.escrow_token_account.to_account_info(),
            to: ctx.accounts.recipient_token_account.to_account_info(),
            authority: ctx.accounts.escrow_account.to_account_info(),
        };
        let cpi_program = ctx.accounts.token_program.to_account_info();
        let cpi_ctx = CpiContext::new(cpi_program, cpi_accounts);
        anchor_spl::token::transfer(cpi_ctx, net_amount)?;
        
        // Transfer fees to agent
        let cpi_accounts = anchor_spl::token::Transfer {
            from: ctx.accounts.escrow_token_account.to_account_info(),
            to: ctx.accounts.agent_fee_account.to_account_info(),
            authority: ctx.accounts.escrow_account.to_account_info(),
        };
        let cpi_ctx = CpiContext::new(cpi_program.clone(), cpi_accounts);
        anchor_spl::token::transfer(cpi_ctx, fee_amount)?;
        
        // Mark as completed
        ctx.accounts.escrow_account.is_active = false;
        
        Ok(())
    }

    pub fn cancel_escrow(ctx: Context<CancelEscrow>) -> Result<()> {
        // Return funds to initializer
        let cpi_accounts = anchor_spl::token::Transfer {
            from: ctx.accounts.escrow_token_account.to_account_info(),
            to: ctx.accounts.initializer_token_account.to_account_info(),
            authority: ctx.accounts.escrow_account.to_account_info(),
        };
        let cpi_program = ctx.accounts.token_program.to_account_info();
        let cpi_ctx = CpiContext::new(cpi_program, cpi_accounts);
        anchor_spl::token::transfer(cpi_ctx, ctx.accounts.escrow_account.amount)?;
        
        ctx.accounts.escrow_account.is_active = false;
        
        Ok(())
    }
}

#[derive(Accounts)]
pub struct InitializeEscrow<'info> {
    #[account(mut)]
    pub initializer: Signer<'info>,
    #[account(
        init,
        payer = initializer,
        space = 8 + 8 + 32 + 32 + 256 + 1 + 2
    )]
    pub escrow_account: Account<'info, EscrowAccount>,
    pub usdc_mint: Account<'info, Mint>,
    pub system_program: Program<'info, System>,
    pub token_program: Program<'info, Token>,
    pub rent: Sysvar<'info, Rent>,
}

#[derive(Accounts)]
pub struct DepositUsdc<'info> {
    #[account(mut)]
    pub from: Account<'info, TokenAccount>,
    #[account(mut)]
    pub to: Account<'info, TokenAccount>,
    #[account(signer)]
    pub authority: AccountInfo<'info>,
    pub token_program: Program<'info, Token>,
}

#[derive(Accounts)]
pub struct ReleaseFunds<'info> {
    #[account(mut, has_one = initializer_pubkey)]
    pub escrow_account: Account<'info, EscrowAccount>,
    #[account(mut)]
    pub escrow_token_account: Account<'info, TokenAccount>,
    #[account(mut)]
    pub recipient_token_account: Account<'info, TokenAccount>,
    #[account(mut)]
    pub agent_fee_account: Account<'info, TokenAccount>,
    pub token_program: Program<'info, Token>,
}

#[derive(Accounts)]
pub struct CancelEscrow<'info> {
    #[account(mut, has_one = initializer_pubkey, close = initializer)]
    pub escrow_account: Account<'info, EscrowAccount>,
    #[account(mut)]
    pub initializer: Signer<'info>,
    #[account(mut)]
    pub escrow_token_account: Account<'info, TokenAccount>,
    #[account(mut)]
    pub initializer_token_account: Account<'info, TokenAccount>,
    pub token_program: Program<'info, Token>,
}

#[account]
pub struct EscrowAccount {
    pub amount: u64,
    pub initializer_pubkey: Pubkey,
    pub usdc_mint: Pubkey,
    pub agreement_terms: String,
    pub is_active: bool,
    pub agent_fee_basis_points: u16,
}