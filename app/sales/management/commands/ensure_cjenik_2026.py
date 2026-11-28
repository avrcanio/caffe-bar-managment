from datetime import datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from artikli.models import Artikl
from sales.models import SalesPriceItem, SalesPriceList
from sales.price_resolution import resolve_active_sales_unit_price

PRICE_LIST_NAME = "Cjenik 28.8.2026"
VALID_FROM = datetime(2026, 8, 28, 0, 0, tzinfo=ZoneInfo("Europe/Zagreb"))
REMARIS_REGULAR_PRICE_LIST_ID = 10

# Explicit artikl_id -> gross EUR from MOZART NOVI CJENIK 2026.ods.
# Shot-section rows map to 0,03 l artikli; bottle deals map to 0,7 l (or combo).
# ODS rows without a matching sellable artikl are omitted on purpose.
ITEMS: list[tuple[int, Decimal, str]] = [
    # TOPLI NAPITCI
    (1162, Decimal("1.80"), "KAVA ESPRESSO"),
    (1164, Decimal("2.00"), "KAVA SA MLIJEKOM MALA"),
    (1163, Decimal("2.20"), "KAVA SA MLIJEKOM VELIKA"),
    (1165, Decimal("2.00"), "KAVA ŠLAG MALA"),
    (1166, Decimal("2.20"), "KAVA ŠLAG VELIKA"),
    (1186, Decimal("2.20"), "KAVA BEZ KOFEINA"),
    (1175, Decimal("2.30"), "KAVA BEZ KOFEINA S MLIJEKOM"),
    (1172, Decimal("2.20"), "CAPPUCCINO VELIKI"),
    (1173, Decimal("2.00"), "CAPPUCCINO MALI"),
    (1184, Decimal("2.70"), "TOPLA ČOKOLADA"),
    (1182, Decimal("2.60"), "NESCAFE"),
    (1174, Decimal("2.50"), "BIJELA KAVA"),
    (1167, Decimal("2.60"), "BIO ČAJ / Čaj Organic Kamilica"),
    (1168, Decimal("2.60"), "BIO ČAJ / Čaj Organic Refreshing Mint"),
    (1169, Decimal("2.60"), "BIO ČAJ / Čaj Organic Voćni mix"),
    (1170, Decimal("2.60"), "BIO ČAJ / Čaj Organic Ginger Lemongrass"),
    (1171, Decimal("2.60"), "BIO ČAJ / Čaj Organic Zeleni"),
    # Bezalkoholna pića
    (1159, Decimal("4.00"), "CIJEĐENA NARANČA 0,30 L"),
    (1161, Decimal("3.50"), "LIMUNADA 0,30 L"),
    (1160, Decimal("4.50"), "CIJEĐENI MIX 0,30 L"),
    (1127, Decimal("3.80"), "NEGAZIRANI SOK 0,2 L / Pago Naranča"),
    (1138, Decimal("3.80"), "NEGAZIRANI SOK 0,2 L / Pago Jagoda"),
    (29, Decimal("3.20"), "JAMNICA SENSATION 0,25 L / limeta kiwano"),
    (1134, Decimal("3.20"), "JAMNICA SENSATION 0,25 L / bazga limun"),
    (30, Decimal("3.00"), "NEGAZIRANA VODA 0,33 L / Jana"),
    (31, Decimal("3.50"), "COCA COLA 0,25 L"),
    (32, Decimal("3.50"), "COCA COLA ZERO 0,25 L"),
    (33, Decimal("3.50"), "FANTA 0,25 L"),
    (34, Decimal("3.50"), "SPRITE 0,25 L"),
    (1117, Decimal("3.50"), "SCHWEPPES 0,25L"),
    (38, Decimal("3.50"), "COCKTA 0,25L"),
    (39, Decimal("4.00"), "ORANGINA 0,25L"),
    (41, Decimal("5.00"), "RED BULL 0,25L"),
    (1118, Decimal("5.00"), "RED BULL 0,25L SUGARFREE"),
    (43, Decimal("4.30"), "HIDRA ISO 0,50L"),
    (45, Decimal("4.90"), "TOMAS HENRY GINGER BEER"),
    (1225, Decimal("3.90"), "JAMNICA NARANČADA 0,33L"),
    (1132, Decimal("3.90"), "JAMNICA LIMUNADA 0,33L"),
    # Vodka 0,03 l
    (1208, Decimal("3.00"), "GORBATSCHOW VODKA 0,03L"),
    (1188, Decimal("3.80"), "TITOS HANDMADE VODKA 0,03L"),
    (1211, Decimal("6.00"), "BELVEDERE 0,03L"),
    (1215, Decimal("6.00"), "GRAY GOOSE 0,03L"),
    # Gin 0,03 l
    (1220, Decimal("4.80"), "TANQUERAY L.D 0,03L"),
    (1217, Decimal("6.70"), "GIN MARE 0,03L"),
    (1212, Decimal("6.00"), "HENDRIKS GIN 0,03L"),
    (1259, Decimal("9.80"), "ROBY MARTON 0,03L"),
    # Tequila 0,03 l
    (1260, Decimal("23.90"), "CAZE AZUL PLATA 0,03L"),
    # Whiskey 0,03 l
    (1183, Decimal("4.50"), "JOHNNIE BLACK 0,03L"),
    (1221, Decimal("6.50"), "JOHNNIE DOUBLE BLACK 0,03L"),
    (1214, Decimal("5.50"), "MONKEY SHOULDER 0,03L"),
    (1213, Decimal("4.70"), "JACK DANIELS 0,03L"),
    (1257, Decimal("5.50"), "PROPER TWELVE 0,03L"),
    # Rum 0,03 l
    (1264, Decimal("49.00"), "DIPLOMATICO AMBASADOR 0,03L"),
    (1258, Decimal("7.60"), "ZACAPA 23 Y 0,03L"),
    (1180, Decimal("4.50"), "BACARDI 0,03L"),
    # Bitteri i likeri 0,03 l
    (1179, Decimal("3.70"), "JEGERMAISTER 0,03L"),
    (1178, Decimal("2.80"), "PELINKOVAC 0,03L"),
    (1189, Decimal("4.20"), "PELINKOVAC ANTIQUE 0,03L"),
    (1181, Decimal("4.00"), "TERANINO 0,03L"),
    (1176, Decimal("4.90"), "RONER VILJAMOVKA 0,03L"),
    (1219, Decimal("3.80"), "RONER POMME APPLE 0,03L"),
    # Pjenušci
    (473, Decimal("35.00"), "FREIXENET NEVADA 0,75L"),
    (478, Decimal("39.00"), "FREIXENET CORDON NEGRO 0,20L"),
    (160, Decimal("199.00"), "MOET ICE 0,75L"),
    # Pivo
    (168, Decimal("3.20"), "BAVARIA BEZALKOHOLNA 0,25 L"),
    (169, Decimal("3.40"), "OŽUJSKO 0,33 L"),
    (170, Decimal("3.90"), "BECKS 0,33 L"),
    (171, Decimal("3.80"), "STELLA ARTOIS 0,33 L"),
    (172, Decimal("5.90"), "LEFFE BLOND 0,33 L"),
    (173, Decimal("5.90"), "LEFFE BRUNE 0,33 L"),
    (174, Decimal("5.90"), "CORONA 0,33 L"),
    (176, Decimal("3.90"), "STAROPRAMEN 0,33 L"),
    (179, Decimal("6.20"), "FRANZISKANER 0,5 L"),
    (180, Decimal("3.20"), "BAVARIA 0,25 L"),
    # Posebna ponuda + 4 soka (boce)
    (1051, Decimal("130.00"), "MONKEY SHOULDER 0,7L + 4 DODATKA"),
    (1224, Decimal("120.00"), "TITOS VODKA 0,7L + 4 RED BULLA"),
    (1029, Decimal("105.00"), "TANQUERAY 0,7L + 4 SOKA"),
    (1135, Decimal("130.00"), "HENDRIKS GIN 0,7L + 4 SOKA"),
    (1040, Decimal("105.00"), "JACK DANIELS 0,7L + 4 SOKA"),
    (945, Decimal("95.00"), "BACARDI 0,7L + 4 SOKA"),
    (983, Decimal("160.00"), "GRAY GOOSE 0,7L + 4 SOKA"),
    (1210, Decimal("160.00"), "BELVEDERE VODKA 0,7L + 4 SOKA"),
]


class Command(BaseCommand):
    help = (
        "Create or update sales price list 'Cjenik 28.8.2026' "
        "(valid_from 28.8.2026 00:00 Europe/Zagreb, Remaris 10)."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Print actions without writing to the database.",
        )

    def handle(self, *args, **options):
        dry_run = options["dry_run"]
        ids = [artikl_id for artikl_id, _price, _label in ITEMS]
        if len(ids) != len(set(ids)):
            dupes = sorted({i for i in ids if ids.count(i) > 1})
            raise CommandError(f"Duplicate artikl_id in ITEMS: {dupes}")

        artikls = Artikl.objects.in_bulk(ids)
        missing = [artikl_id for artikl_id in ids if artikl_id not in artikls]
        if missing:
            raise CommandError(f"Artikl ids not found: {missing}")

        def run():
            price_list = SalesPriceList.objects.filter(name=PRICE_LIST_NAME).first()
            if price_list:
                dirty = []
                # Do not move an already-created list back to a future valid_from.
                if price_list.valid_to is not None:
                    price_list.valid_to = None
                    dirty.append("valid_to")
                if not price_list.is_active:
                    price_list.is_active = True
                    dirty.append("is_active")
                if price_list.remaris_price_list_id != REMARIS_REGULAR_PRICE_LIST_ID:
                    price_list.remaris_price_list_id = REMARIS_REGULAR_PRICE_LIST_ID
                    dirty.append("remaris_price_list_id")
                if not price_list.remaris_sync_transfer_pos:
                    price_list.remaris_sync_transfer_pos = True
                    dirty.append("remaris_sync_transfer_pos")
                if dirty:
                    if dry_run:
                        self.stdout.write(
                            f"DRY-RUN update list id={price_list.id} fields={dirty}"
                        )
                    else:
                        price_list.save(update_fields=dirty + ["updated_at"])
                        self.stdout.write(f"Updated list id={price_list.id} fields={dirty}")
                else:
                    self.stdout.write(f"Using existing list id={price_list.id}")
            elif dry_run:
                self.stdout.write(
                    f"DRY-RUN create SalesPriceList name={PRICE_LIST_NAME!r} "
                    f"valid_from={VALID_FROM.isoformat()} remaris_id={REMARIS_REGULAR_PRICE_LIST_ID}"
                )
                price_list = None
            else:
                price_list = SalesPriceList.objects.create(
                    name=PRICE_LIST_NAME,
                    is_active=True,
                    is_default=False,
                    valid_from=VALID_FROM,
                    valid_to=None,
                    remaris_price_list_id=REMARIS_REGULAR_PRICE_LIST_ID,
                    remaris_sync_transfer_pos=True,
                )
                self.stdout.write(f"Created list id={price_list.id} name={PRICE_LIST_NAME!r}")

            created = 0
            updated = 0
            unchanged = 0

            for artikl_id, price, label in ITEMS:
                artikl = artikls[artikl_id]
                current = resolve_active_sales_unit_price(artikl_id)
                current_txt = "None" if current is None else f"{current:.2f}"
                existing = None
                if price_list is not None:
                    existing = SalesPriceItem.objects.filter(
                        price_list=price_list,
                        artikl=artikl,
                    ).first()

                if existing and existing.unit_price_gross == price and existing.is_active:
                    unchanged += 1
                    self.stdout.write(
                        f"  KEEP [{artikl.id}] {artikl.name} {price} EUR  "
                        f"(now {current_txt})  ods={label}"
                    )
                    continue

                action = "create" if existing is None else "update"
                old = "—" if existing is None else f"{existing.unit_price_gross:.2f}"
                self.stdout.write(
                    f"  {action.upper()} [{artikl.id}] {artikl.name}: "
                    f"{old} -> {price} EUR  (now {current_txt})  ods={label}"
                )

                if dry_run:
                    if existing is None:
                        created += 1
                    else:
                        updated += 1
                    continue

                if existing is None:
                    SalesPriceItem.objects.create(
                        price_list=price_list,
                        artikl=artikl,
                        unit_price_gross=price,
                        is_active=True,
                        note=label,
                    )
                    created += 1
                else:
                    existing.unit_price_gross = price
                    existing.is_active = True
                    existing.note = label
                    existing.save(update_fields=["unit_price_gross", "is_active", "note"])
                    updated += 1

            if (
                not dry_run
                and price_list is not None
                and (created or updated)
                and price_list.remaris_applied_at
            ):
                SalesPriceList.objects.filter(pk=price_list.pk).update(
                    remaris_applied_at=None
                )
                self.stdout.write(
                    "Cleared remaris_applied_at so Celery will re-sync changed items."
                )

            prefix = "Dry-run complete" if dry_run else "Complete"
            self.stdout.write(
                self.style.SUCCESS(
                    f"{prefix}. list={PRICE_LIST_NAME!r} "
                    f"created={created} updated={updated} unchanged={unchanged} "
                    f"total={len(ITEMS)} valid_from={VALID_FROM.isoformat()}"
                )
            )

        if dry_run:
            run()
        else:
            with transaction.atomic():
                run()
