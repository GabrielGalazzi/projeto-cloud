# Payments Admin Panel

A simple React + TypeScript admin panel for the FastAPI backend in this project.

It is designed for the architecture shown in the assignment:
- React frontend hosted on **S3 + CloudFront**
- API calls sent only to **API Gateway**
- Backend handled by **Lambda** and persisted in **DynamoDB**
- Payment creation triggers the async flow through **SQS** and the worker/Lambda path

## Features
- Create, list, edit, and delete users
- Create, list, filter, edit, and delete payments
- Change payment status to demonstrate processing flow
- Health check and status summary cards
- Auto-refresh for transaction status monitoring

## API contract used
The app expects these endpoints:
- `GET /health`
- `GET /users`
- `POST /users`
- `PATCH /users/{user_id}`
- `DELETE /users/{user_id}`
- `GET /payments?offset=0&limit=100&user_id=&status=`
- `POST /payments`
- `PATCH /payments/{payment_id}`
- `DELETE /payments/{payment_id}`

## Local setup
1. Install dependencies:
   ```bash
   npm install
   ```
2. Copy `.env.example` to `.env` and set your API Gateway URL.
3. Run locally:
   ```bash
   npm run dev
   ```

## Deployment notes for S3 + CloudFront
- Build the app with `npm run build`.
- Upload the `dist/` folder to S3.
- Point CloudFront to the S3 bucket.
- Configure CloudFront to serve `index.html` for SPA routes.
- Make sure API Gateway CORS allows the CloudFront domain.

## Environment variable
- `VITE_API_BASE_URL`: the full base URL of API Gateway, including stage when needed.

Example:
```bash
VITE_API_BASE_URL=https://abc123.execute-api.us-east-1.amazonaws.com/prod
```
