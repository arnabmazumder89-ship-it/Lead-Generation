# n8n Automation Workflows

This directory contains n8n workflow templates for automating lead management.

## Workflows

### 1. lead_created.json
**Trigger:** Webhook from backend when a new lead is created

**Actions:**
- Send welcome email to the lead
- Notify sales team
- Schedule follow-up reminder (24 hours)

**Webhook URL:** `https://your-n8n-instance/webhook/lead`

### 2. lead_follow_up.json
**Trigger:** Scheduled (runs every 24 hours)

**Actions:**
- Query database for leads needing follow-up
- Send follow-up emails automatically
- Update lead status

### 3. lead_converted.json
**Trigger:** Webhook when lead status changes to CONVERTED

**Actions:**
- Send welcome message to new customer
- Notify team about conversion
- Update CRM and other systems

## Installation

1. Access your n8n instance
2. Go to Workflows → Import from File
3. Select each workflow JSON file
4. Activate the workflows
5. Copy the webhook URLs and update `backend/.env` with `N8N_WEBHOOK_URL`

## Configuration

Update the `N8N_WEBHOOK_URL` in your backend `.env` file:

```
N8N_WEBHOOK_URL=https://your-n8n-instance/webhook/lead
```

## Customization

These workflows use Function nodes with placeholder code. Replace with actual integrations:

- **Email:** Use Email node or service like SendGrid
- **Notifications:** Use Slack, Microsoft Teams, or other notification services
- **CRM Updates:** Connect to Salesforce, HubSpot, or your CRM system
- **Database Queries:** Use HTTP Request nodes to query your backend API

## Testing

1. Create a test lead through the frontend
2. Check n8n execution logs to verify workflow triggered
3. Verify emails/notifications are sent
4. Check that follow-ups are scheduled correctly
