-- Invariant: For every non-cancelled order, settled captured payments must equal
-- GMV + shipping and settled refund payments must equal order refund_cents.
select
    order_id,
    gmv_cents,
    shipping_cents,
    captured_payment_cents,
    refund_cents,
    refunded_payment_cents
from {{ ref('fct_orders') }}
where captured_payment_cents <> (gmv_cents + shipping_cents)
   or refunded_payment_cents <> refund_cents
