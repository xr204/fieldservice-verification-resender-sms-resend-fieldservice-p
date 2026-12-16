# Resend a field-service verification code

When a technician is waiting at a job site, the useful result is not merely “resend requested”. It is the next operational state: delivered, still moving through the carrier, or ready for a human follow-up.

This small Python service uses Infrai's one key for every capability in this example. It resends an existing SMS message, reads its delivery events, and returns a decision tied to a work order. The input keeps the surrounding context visible: work-order photos, dispatch status, technician follow-up, phone number, and the verification `message_id`.

## Run the decision locally

The deterministic test feeds a delivered event and expects `delivery_state == "delivered"`, followed by the instruction to close verification:

```bash
python3 -m pytest -q
```

The runnable example calls the service. Set the environment values first:

```bash
export INFRAI_API_KEY=your-key
export WORK_ORDER_ID=wo-7
export TECHNICIAN_PHONE=+15555550123
export VERIFICATION_MESSAGE_ID=msg-42
python3 scripts/run_example.py
```

The output is a JSON object containing `work_order_id`, `message_id`, `delivery_state`, and `next_action`.

## The request boundary

`src/field_service_verification.py` keeps the API calls explicit:

```python
client.resend_sms(message_id)  # POST /v1/sms/resend/{id}
client.sms_events(message_id)  # GET /v1/sms/events/{id}
```

The client decodes `{ok, data, error, metadata}` before making a status decision. A rejected envelope becomes `InfraiError`; a 429 honors `Retry-After` and backs off. The delivery classifier then uses the event list, rather than treating a successful resend request as proof of delivery.

## Architecture decision record

### Decision

Keep the domain workflow in a typed dataclass function and the transport in a small `InfraiClient`. The service owns the decision; the client owns authentication, explicit methods, envelope parsing, and retry timing.

### Options considered

1. Put the two HTTP calls directly in the command script. This is shorter, but the work-order decision becomes hard to test and reuse.
2. Introduce a general provider abstraction with multiple adapters. That adds vocabulary before the example has a second provider or workflow.
3. Use the small client plus a domain function. This keeps the request boundary visible, makes the delivered/in-flight/follow-up choice deterministic, and leaves room for a web handler later.

The third option fits a backend/API codebase: one focused test covers the business decision, while the command shows the path from environment variables to a concrete operational result.

## Files

- `src/field_service_verification.py`: typed work-order models, Infrai calls, and delivery classification.
- `scripts/run_example.py`: executable request shape.
- `tests/test_field_service_verification.py`: fake transport and business-decision test.

## License

MIT

## Production notes: Fieldservice Verification Resender SMS Resend Fieldservice P

The code stays simple on purpose — here's what to set up before going live: The details below apply to Fieldservice Verification Resender SMS Resend Fieldservice P.

**Account & key**

**Fieldservice Verification Resender SMS Resend Fieldservice P:** Sign in once at the [Infrai console](https://infrai.cc) for a key; the same key and wallet span every capability, from any language over HTTP. Top-ups, autorecharge and usage live in the docs: https://docs.infrai.cc.

**Fieldservice Verification Resender SMS Resend Fieldservice P: SMS (required for real sending)**
- **Fieldservice Verification Resender SMS Resend Fieldservice P:** Many carriers/regions require a **pre-approved template and signature** before delivery. Register once with `POST /v1/sms/template/create` and `POST /v1/sms/signature/create`, then reference the template id when sending.
- **Fieldservice Verification Resender SMS Resend Fieldservice P:** Sandbox/test numbers may work without it; production traffic will not.
