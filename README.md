<div align="center">

<img src="tour_desk/public/images/tourdesk-logo.svg" width="72" alt="TourDesk logo">

# TourDesk

**Travel agency packages and bookings on Frappe**

Tour Packages & Itineraries · Departures with Seat Inventory · Per-Traveller Pricing · Early-Bird, Group & Promo Discounts · Holds, Deposits & Balances · Cancellation Policies · Payments & Refunds · Rooming Lists & Passport Checks · Agent Commission · Online Tour Catalogue · Manage My Trip

![Frappe](https://img.shields.io/badge/Frappe-v14%20%7C%20v15%20%7C%20v16-0089FF?logo=frappe&logoColor=white)
![ERPNext](https://img.shields.io/badge/ERPNext-optional-2F9E44)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-yellow)

</div>

---

TourDesk runs a tour operator or travel agency, from the first enquiry to the trip home.

- **Packages**:
  - an itinerary day by day and what is included and not
  - supplier components that give a **cost per person** and margin
  - prices by room (twin share, single supplement, triple reduction, child with or without a bed, infant)
  - seasonal adjustments and a group discount
- **Departures** are the scheduled dates of a package. Each has a seat **capacity** and a **guarantee size**, and goes from *Open* to *Guaranteed* to *Full* as it sells. It can carry an **early-bird offer**.
- **Booking**:
  - staff turn enquiries into **quotations**, or customers book on the public **tour catalogue**
  - a hold keeps the seats for a while (under a row lock, so two people cannot take the last seat)
  - each traveller is priced by type and room, and discounts, extras and agent commission are applied
  - a **deposit** is due now and the **balance** a set number of days before departure
- **Payments**: a deposit confirms the booking and full payment marks it paid. Cancellations are charged under a **cancellation policy**, and refunds are recorded against the booking.
- **Customers** get a private **manage-my-trip** link where they see their trip and payments and fill in names and passports. TourDesk flags passports that expire too soon after the return.
- **Operations** print **rooming lists**, build **departure costs** from the package and watch **margin** per departure.
- With ERPNext installed, confirmed bookings become **draft Sales Invoices**.

## Table of contents

- [Features](#features)
- [Modules and DocTypes](#modules-and-doctypes)
- [Installation](#installation)
- [Getting started](#getting-started)
- [Booking life cycle](#booking-life-cycle)
- [Prices](#prices)
- [Deposits, balances and cancellations](#deposits-balances-and-cancellations)
- [Website](#website)
- [Roles](#roles)
- [Reports, pages and print formats](#reports-pages-and-print-formats)
- [Automation](#automation)
- [Demo data](#demo-data)
- [Running tests](#running-tests)
- [Project structure](#project-structure)
- [License](#license)

## Features

### Setup
- **Destinations**, and **suppliers** (hotels, airlines, transport, guides, activities, visas).
- **Cancellation policies**: charges by days before departure, which may only rise as departure nears.
- **Partner agents** with a commission rate.
- **Promo codes**: a percentage or an amount, with dates, an optional package, a smallest party and a use limit.
- **Settings**:
  - deposit %, days before departure the balance is due, hold time and overbooking allowance
  - the ages that make a child or an infant, and the months a passport must stay valid after the return
  - online booking, payment instructions and booking terms

### Products
- **Packages**:
  - code, destination, category, nights (days are worked out), guarantee size and seats
  - highlights, description, inclusions and exclusions, and an image
  - an itinerary checked against the package length
  - prices for each room and traveller type, a deposit override, a group discount and a cancellation policy
  - **seasons** that raise or lower prices between dates
  - **components** (per person, per room per night, or per group), giving the cost per person and margin
- **Schedule departures** creates a run of dates at a fixed interval from a package.
- **Departures**:
  - capacity and guarantee size, seats booked and left, and status (Open, Guaranteed, Full, Closed, Departed, Cancelled)
  - an extra price adjustment, the season found from the package, and an early-bird deadline and discount
  - tour leader
  - **costs from the package** for the travellers actually booked (rooms counted from the rooming), and revenue, margin and margin %
  - **close or reopen sales**, and **cancel a departure**, which cancels its bookings without charge

### Bookings
- **Enquiries**: source, interest, party size, budget, follow-up date and owner, with statuses New, Contacted, Quoted, Won and Lost. *Quote a departure* makes a quotation with one row per traveller.
- **Bookings**:
  - the customer, an agent and the sales person
  - **travellers** linked to the traveller register, with type, room, birth date and passport. A birth date sets the type, and each passport is checked.
  - extras, a promo code, and the rooms needed (with unmatched twin sharers flagged)
  - subtotal, early-bird, group and promo discounts, extras, total and commission
  - deposit, balance date, paid, outstanding and a payment state: *Due*, *Deposit Paid*, *Overdue* or *Paid*
- **Seat holds**: seats are checked with the departure row locked, and holds that run out stop counting and turn back into quotations.
- **Confirmation** checks the seats again if needed and adds the travellers to the register. It emails the customer their trip link and warns staff about passports.
- **Traveller register**: passport (unique), birth date, nationality, dietary and medical notes, emergency contact and trip history.

### Finance
- **Payments**: deposits, balances and other payments, submitted and cancellable, with a receipt. A deposit confirms a held booking and the full amount marks it *Fully Paid*. Cancelling a payment reverses this.
- **Refunds** cannot be more than was paid. A cancelled booking shows its **charge**, **refund due** or the amount **still owed**.

## Modules and DocTypes

19 DocTypes in 4 modules, all prefixed **TD**.

| Module | DocTypes |
|---|---|
| **TD Setup** | TourDesk Settings, TD Destination, TD Supplier, TD Cancellation Policy (+ Rule), TD Agent, TD Promo Code |
| **TD Products** | TD Package (+ Itinerary Day, Component, Season Rate), TD Departure (+ Cost) |
| **TD Bookings** | TD Traveller, TD Enquiry, TD Booking (+ Traveller, Addon) |
| **TD Finance** | TD Payment |

## Installation

| Branch | Frappe | Python |
|---|---|---|
| [`version-16`](https://github.com/usama425/TourDesk/tree/version-16) | v16 | 3.14 |
| [`version-15`](https://github.com/usama425/TourDesk/tree/version-15) | v15 | 3.10 or newer |
| [`version-14`](https://github.com/usama425/TourDesk/tree/version-14) | v14 | 3.10 or newer |

```bash
cd ~/frappe-bench
bench get-app https://github.com/usama425/TourDesk --branch version-16   # or version-15 / version-14

bench --site your-site.local install-app tour_desk
bench --site your-site.local migrate
```

On install, TourDesk adds:
- **Roles**: TD Manager, TD Sales, TD Operations and TD Accounts.
- **A *Standard* cancellation policy**: 10% from 60 days out, 50% from 30, 75% from 14, then 100%.
- **With ERPNext installed**: a company and tour item in settings, and *Customer* and *Sales Invoice* fields on bookings.

There are no other dependencies.

## Getting started

1. Check **TourDesk Settings**: deposit, balance days, hold hours, passport months, payment instructions and terms.
2. Add **destinations** and **suppliers**.
3. Create a **package** with its itinerary, prices, seasons and components. Tick *Show on the Website*.
4. Use **Schedule Departures** on the package, or add departures one at a time.
5. Take bookings at the desk (or from enquiries), or let customers book at **/tours**. Record payments as they arrive.

## Booking life cycle

```
Quotation ─hold─▶ On Hold ─deposit or confirm─▶ Confirmed ─full payment─▶ Fully Paid ─trip ends─▶ Travelled
    ▲                │                                │                         │
    └──hold expires──┘                                └───────── cancel ────────┴──▶ Cancelled (charge, refund)
```

- Quotations hold no seats.
- Holds, confirmed bookings and paid bookings count against the capacity. A hold stops counting once it expires.

## Prices

| Traveller | Fare |
|---|---|
| Adult, twin share | the package's twin price |
| Adult, single | twin price + single supplement |
| Adult, triple | twin price − triple reduction |
| Child | the child price, or the no-bed price |
| Infant | the infant price (no seat) |

1. Each fare is adjusted by the **season** for the departure date plus the departure's own **adjustment**.
2. **Early-bird** discount: when the booking is made by the deadline.
3. **Group** discount: when the paying travellers reach the package's group size.
4. **Promo** discount: on what is left.
5. **Extras** are added on top. Agent **commission** is worked out on the total without extras.

## Deposits, balances and cancellations

- **Deposit**: the package's or the settings' percentage, due when the booking is made.
- **Balance**: due a set number of days before departure. A booking made inside that window pays everything at once.
- **Cancellation**: the policy rule with the most days that still applies sets the charge. Cancelling closer to departure than every rule costs the full price.
  - Paid more than the charge: the difference is the **refund due**.
  - Paid less: the rest is **still owed**.
  - Managers may waive the charge.

## Website

| Page | What it does |
|---|---|
| `/tours` | the catalogue of published packages, filtered by destination and kind |
| `/tours/<code>` | the package with its itinerary, inclusions, departures with seats and early-bird offers, a live price and **online booking** that holds seats |
| `/my-trip/<token>` | the customer's trip: status, totals, payments, payment instructions, the itinerary, traveller and passport details to fill in, and a cancellation request |

Links to the trip page carry a random token, and only its hash is stored. Each email issues a fresh link. Online booking and quotes are rate limited.

## Roles

| Role | Can |
|---|---|
| TD Manager | everything: settings, policies, waiving cancellation charges |
| TD Sales | enquiries, bookings, travellers, agents and promo codes; hold, confirm and cancel |
| TD Operations | packages, departures, costs, rooming lists, closing and cancelling departures |
| TD Accounts | payments and refunds |

## Reports, pages and print formats

**Desk page**: the **Departure Board** shows three months of departures per package, with seats booked, guarantee status and load.

**Reports**
| Report | Shows |
|---|---|
| TD Booking Register | every booking with status, source, agent, seats, totals, payments and balance date |
| TD Sales by Package | bookings, conversion, travellers, revenue per traveller and cancellation charges |
| TD Departure Load | seats booked (and on hold) against capacity and the guarantee |
| TD Passport Check | travellers departing soon with missing or too-short passports |
| TD Departure Profitability | revenue, costs and margin per departure |
| TD Outstanding Balances | what customers owe: deposits due, balances due soon, overdue, cancellation charges |
| TD Agent Commission | sales and commission per agent, earned and pending |

**Print formats**
- TD Booking Confirmation (a quotation until confirmed): travellers, fares, discounts, the payment schedule and the dated itinerary
- TD Payment Receipt
- TD Rooming List

**Workspace**: six number cards, four charts, shortcuts and links to every list and report. On Frappe v16, a dock with one sidebar per module.

## Automation

| Every | Job |
|---|---|
| Hour | expired holds turn back into quotations |
| Day | departures that left are marked *Departed*, finished trips become *Travelled* (updating travellers' histories), balance reminders go out a week before the due date, and staff are alerted about departures not yet guaranteed |

Settings has a *Run Scheduled Checks Now* button.

## Demo data

*TourDesk Settings → Load Demo Data* creates:
- three destinations, six suppliers, two agents and a promo code
- three packages with itineraries, costs and seasons
- departures that have already travelled (with their costs) and departures on sale
- bookings made through the real code on the days they would have been made: quotations, holds, deposits, full payments, an overdue balance and a cancellation
- five enquiries

## Running tests

```bash
# pure logic: fares, discounts, schedules, cancellations, seats, rooms, ages, passports
bench --site your-site.local run-tests --app tour_desk --module tour_desk.tests.test_calculations

# integration: costs, prices, holds and capacity, payments, promo limits, cancellations, passports, departures
bench --site your-site.local run-tests --app tour_desk --module tour_desk.tests.test_tour_desk
```

## Project structure

```
tour_desk/
├── api.py                  # website quote and booking, manage-my-trip, the departure board, settings buttons
├── hooks.py · install.py · tasks.py
├── utils/
│   ├── pricing.py          # fares, seasons, discounts, schedules, cancellations, rooms (pure)
│   ├── inventory.py        # seats, holds, departure status (pure)
│   ├── travel.py           # ages, traveller types, passports, dates (pure)
│   ├── catalogue.py        # packages, departures, costs, margins
│   ├── bookings.py         # bookings, holds, confirmation, payments, cancellations, the customer's link
│   ├── printing.py         # data for print formats (jinja)
│   ├── erpnext.py          # optional Sales Invoices
│   └── notify.py · reports.py · demo.py · settings.py · roles.py
├── td_setup/ td_products/ td_bookings/ td_finance/
├── www/                    # tours, tour, my-trip
├── templates/emails/       # booking, payment
└── tests/
```

## Contributing

Bug reports, ideas and pull requests are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) for the development setup, code style and how to run the tests, and use the [issue forms](https://github.com/usama425/TourDesk/issues/new/choose) to report a bug or request a feature.

Security problems should be reported privately as described in [SECURITY.md](SECURITY.md).

## License

MIT. See [license.txt](license.txt).
