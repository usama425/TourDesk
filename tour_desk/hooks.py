app_name = "tour_desk"
app_title = "TourDesk"
app_publisher = "Usama Abdullah"
app_description = "Travel agency operations: packages, departures with seat inventory, bookings with per-traveller pricing, deposits, cancellations, payments, rooming lists, agent commissions, an online tour catalogue and a manage-my-trip page"
app_email = "uabdullah425@gmail.com"
app_license = "MIT"
required_apps = ["frappe"]

add_to_apps_screen = [
	{
		"name": "tour_desk",
		"logo": "/assets/tour_desk/images/tourdesk-logo.svg",
		"title": "TourDesk",
		"route": "/desk/tourdesk",
		"has_permission": "tour_desk.utils.roles.has_app_permission",
	}
]

# Assets
app_include_css = "/assets/tour_desk/css/tour_desk.css"
app_include_js = "/assets/tour_desk/js/tour_desk.js"
web_include_css = "/assets/tour_desk/css/tour_desk_web.css"

# Installation
after_install = "tour_desk.install.after_install"
after_migrate = "tour_desk.install.after_migrate"
before_uninstall = "tour_desk.install.before_uninstall"
before_tests = "tour_desk.install.before_tests"

# The tour catalogue and the customer's manage-my-trip page (reached through a link with a token)
website_route_rules = [
	{"from_route": "/tours/<code>", "to_route": "tour"},
	{"from_route": "/my-trip/<token>", "to_route": "my-trip"},
]

scheduler_events = {
	"hourly": ["tour_desk.tasks.hourly"],
	"daily": ["tour_desk.tasks.daily"],
}

jinja = {"methods": ["tour_desk.utils.printing.td_rooming", "tour_desk.utils.printing.td_package"]}
