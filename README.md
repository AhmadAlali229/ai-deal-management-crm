# Deal IQ

Deal IQ is a sales intelligence platform for helping sales teams understand clients, track opportunities, and use AI to move faster in daily sales work.

## Bader work :
- Authentication System

  We use Simple JWT as a flexible authentication layer alongside Django Auth to manage users and permissions:

  Django Auth: Handles the core logic for user management, sessions, and fine-grained permissions.

  Simple JWT: Replaces traditional cookies with Token-based authentication to ensure the API is stateless and secure.

  Why JWT? It provides the necessary flexibility to support modern REST APIs, mobile applications, and frontend frameworks like React and Next.js more efficiently than standard sessions.
