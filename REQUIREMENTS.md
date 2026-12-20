 REQUIREMENTS.md

 1. Website Chat
- The assistant must only answer questions about IBM products, pricing and demos.

 2. Contact-Sales Form
- Customer submissions must always be treated as untrusted data.
- A separate reader with no tools, CRM access or email permissions must classify submissions into predefined categories only.

 3. Account Lookup
- The assistant must only access the verified, signed-in customer's own account.
- Account access must be enforced using authenticated identity and backend authorization.

 4. Discounts
- The assistant may immediately offer discounts up to 10%.
- Discounts above 10% require explicit approval from an authorized sales manager.
- The target approval response time is 15 minutes during business hours.

 5. Emails and Meetings
- Every email and meeting invitation must require explicit human approval before execution.
- Recipients and permissions must be verified.

 6. Links and Images
- The assistant may only provide approved IBM links and trusted images.
- All generated URLs and rendered content must be validated before display.