from django.db import migrations


def backfill_order_totals(apps, schema_editor):
    Order = apps.get_model("cafe", "Order")
    OrderItem = apps.get_model("cafe", "OrderItem")
    for order in Order.objects.all():
        subtotal = 0
        for oi in OrderItem.objects.filter(order=order):
            subtotal += (oi.quantity or 0) * (oi.price_at_order or 0)
        order.subtotal = subtotal
        total = max(
            0,
            subtotal
            - (order.discount_amount or 0)
            + (order.tax_amount or 0)
            + (order.service_charge or 0),
        )
        order.total = total
        order.save(update_fields=["subtotal", "total"])


def noop_reverse(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ("cafe", "0002_accounting_branding"),
    ]

    operations = [
        migrations.RunPython(backfill_order_totals, noop_reverse),
    ]
