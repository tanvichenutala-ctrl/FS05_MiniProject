# Tool-calling loop: get order status

1. User asks: “What is the status of order 41?”
2. The model receives the request and a `get_order_status(order_id)` schema.
3. The model requests the tool with `order_id=41`.
4. The application validates the arguments and checks permissions, then executes the tool.
5. The application returns the result to the model.
6. The model uses the result to answer the user.

The model proposes a tool call; application code validates, authorizes, executes, and returns the result. In FS07 mock mode, deterministic routing simulates the model's selection and is labeled mock.
