# Barbershop Secretary SuiteCRM Telegram Bot

This project provides a Telegram bot for registering haircut appointments, integrated with SuiteCRM. The bot allows users to view available dates and times, register as contacts, and book appointments directly via Telegram.

## Features

- Show available dates (2 weeks) and paginate weeks
- Show available time slots for each date
- Book a slot (status set to "Booked" in SuiteCRM)
- Register and store user as a SuiteCRM Contact
- Back navigation

## Project Structure

- `suite-crm/` — SuiteCRM Docker Compose setup
- `telegram-bot/` — Telegram bot source code and Docker setup

## Prerequisites

- Docker and Docker Compose installed
- Telegram bot token (from [BotFather](https://core.telegram.org/bots#botfather))
- SuiteCRM instance (provided in this repo via Docker Compose)

## Quick Start

### 1. Start SuiteCRM

```sh
cd suite-crm
docker compose up -d
```

Wait for the database and SuiteCRM to initialize (may take a few minutes).

### 2. Configure the Telegram Bot

Edit `telegram-bot/config.yaml`:

```yaml
telegram_token: "<your-telegram-bot-token>"
suitecrm:
  url: "http://suitecrm-app:8080"
  client_id: "<suitecrm-client-id>"
  client_secret: "<suitecrm-client-secret>"
  username: "<suitecrm-username>"
  password: "<suitecrm-password>"
```

- `telegram_token`: Your Telegram bot token.
- `suitecrm.url`: Internal URL for SuiteCRM (as seen by the bot container).
- `suitecrm.client_id` / `suitecrm.client_secret`: OAuth credentials for SuiteCRM API.
- `suitecrm.username` / `suitecrm.password`: SuiteCRM user credentials for API access.

**Do not share your credentials publicly.**

### 3. Build and Run the Telegram Bot

```sh
cd telegram-bot
docker compose up --build -d
```

The bot will connect to SuiteCRM and start polling for Telegram messages.

## Usage

- Start a chat with your bot on Telegram.
- Use `/start` to begin registration and booking.
- Follow the prompts to register your phone and book an appointment.

## Stopping the Services

To stop all containers:

```sh
cd suite-crm
docker compose down

cd ../telegram-bot
docker compose down
```

## Notes

- The bot and SuiteCRM communicate over a Docker network.
- Ensure the SuiteCRM API is accessible from the bot container.
- For production, secure your credentials and consider HTTPS for SuiteCRM.

---
