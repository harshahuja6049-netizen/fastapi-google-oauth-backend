# OAuth Authentication Flow Testing Guide

## Complete Testing Flow

### Step 1: Start the OAuth Flow
1. **Open your browser** and go to: `http://127.0.0.1:5000/login`
2. **Complete Google OAuth** - you'll be redirected to `/auth`

### Step 2: Get the JWT Token
1. **After OAuth completion**, you'll see a response with `access_token`
2. **Copy the `access_token`** value from the response
3. **Alternative**: Visit `/session/token` to get the token from your session

### Step 3: Test JWT Authentication
1. **Use the token** in the Authorization header: `Bearer <your_token>`
2. **Test with `/test-jwt`** endpoint to verify the token works
3. **Test with `/users/me-bearer`** endpoint

### Step 4: Test Protected API Routes
1. **Use the same token** for all protected endpoints
2. **Add header**: `Authorization: Bearer <your_token>`
3. **Test any of these endpoints**:
   - `/api/v1/orders/`
   - `/api/v1/payments/`
   - `/api/v1/restaurants/`

## Example cURL Commands

### Get JWT Token from Session
```bash
curl -X GET "http://127.0.0.1:5000/session/token" \
  -H "Cookie: fastapi_session=<your_session_cookie>"
```

### Test JWT Authentication
```bash
curl -X GET "http://127.0.0.1:5000/test-jwt" \
  -H "Authorization: Bearer <your_jwt_token>"
```

### Test Protected API Endpoint
```bash
curl -X GET "http://127.0.0.1:5000/api/v1/orders/" \
  -H "Authorization: Bearer <your_jwt_token>"
```

## Troubleshooting

### "Not authenticated" Error
- **Cause**: Missing or invalid JWT token
- **Solution**: Complete OAuth flow and use the returned `access_token`

### "Missing Bearer token" Error
- **Cause**: Authorization header not set correctly
- **Solution**: Use format: `Authorization: Bearer <token>`

### "Token has expired" Error
- **Cause**: JWT token expired (30 minutes)
- **Solution**: Complete OAuth flow again to get a new token

## Key Endpoints

- **`/login`** - Start OAuth flow (browser only)
- **`/auth`** - OAuth callback, returns JWT token
- **`/session/token`** - Get current JWT token from session
- **`/test-jwt`** - Test JWT authentication
- **`/users/me-bearer`** - Get user info with Bearer token
