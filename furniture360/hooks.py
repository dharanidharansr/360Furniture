app_name = "furniture360"
app_title = "Furniture360"
app_publisher = "dharanidharansr"
app_description = "Frappe Evaluation"
app_email = "dharanidharan.sr@outlook.com"
app_license = "mit"

# Customer commerce has its own listener, credentials and durable message records.
after_install = "furniture360.api.commerce_setup.setup"
after_migrate = "furniture360.api.commerce_setup.setup"

# Apps
# ------------------
app_include_js="/assets/furniture360/js/backorder.js?v1"
scheduler_events = {
	"cron": {
        "0 20 * * *":[
            "furniture360.api.telegram.todays"
        ]
    }
}
doc_events={
    "Customer": {
        "validate": "furniture360.api.commerce_setup.validate_customer"
    },
    "Stock Entry":{
        "on_submit":"furniture360.api.backorder.on_stock_submit"
    },
    "Purchase Receipt":{
        "on_submit":"furniture360.api.backorder.on_stock_submit"
    },
    "Purchase Invoice":{
        "on_submit":"furniture360.api.backorder.on_stock_submit"
    },
    "Stock Reconciliation":{
        "on_submit":"furniture360.api.backorder.on_stock_submit"
    },
    "Sales Invoice":{
        "on_submit":"furniture360.api.backorder.on_stock_submit"
    },
    "Delivery Note":{
        "validate":"furniture360.api.dispatch_evidence.on_delivery_note_validate",
        "before_submit":"furniture360.api.dispatch_evidence.validate_dispatch",
        "on_submit":"furniture360.api.backorder.on_stock_submit"
    },
    "Dispatch Evidence":{
        "on_trash":"furniture360.api.dispatch_evidence.prevent_deletion"
    }
}
# required_apps = []

# Each item in the list will be shown as an app in the apps page
# add_to_apps_screen = [
# 	{
# 		"name": "furniture360",
# 		"logo": "/assets/furniture360/logo.png",
# 		"title": "Furniture360",
# 		"route": "/furniture360",
# 		"has_permission": "furniture360.api.permission.has_app_permission",
# 	}
# ]

# The dock, the rail down the left of the desk, is a document rather than a hook. Author it in
# Manage Dock on a developer-mode site and press Export to App, and it is written to
# `furniture360/dock/furniture360/furniture360.json` for git to carry. An app that ships none has no
# rail: its sidebar gets a switcher in the header instead.
#
# A companion app, one that extends a host app rather than standing on its own, says so with
# `mount_on` on that same record, and its entries are appended to the host's rail. Mounting keeps
# the companion off the apps screen, so it takes precedence over any add_to_apps_screen above.

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/furniture360/css/furniture360.css"
# app_include_js = "/assets/furniture360/js/furniture360.js"

# include js, css files in header of web template
# web_include_css = "/assets/furniture360/css/furniture360.css"
# web_include_js = "/assets/furniture360/js/furniture360.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "furniture360/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
doctype_js = {"Delivery Note": "public/js/delivery_note.js"}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_kanban_js = {"doctype" : "public/js/doctype_kanban.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Svg Icons
# ------------------
# include app icons in desk
# app_include_icons = "furniture360/public/icons.svg"

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
# 	"Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# automatically load and sync documents of this doctype from downstream apps
# importable_doctypes = [doctype_1]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
# 	"methods": "furniture360.utils.jinja_methods",
# 	"filters": "furniture360.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "furniture360.install.before_install"
# after_install = "furniture360.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "furniture360.uninstall.before_uninstall"
# after_uninstall = "furniture360.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "furniture360.utils.before_app_install"
# after_app_install = "furniture360.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "furniture360.utils.before_app_uninstall"
# after_app_uninstall = "furniture360.utils.after_app_uninstall"

# Build
# ------------------
# To hook into the build process

# after_build = "furniture360.build.after_build"

# To hook into the build process of other apps
# The list of apps being built is passed as an argument

# after_app_build = "furniture360.build.after_app_build"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "furniture360.notifications.get_notification_config"

# Awesome Bar
# -----------
# Extra search results: list of dicts with label, description, route, index.
# route: ["List", "ToDo"], "/desk/docs/some/page", or "https://example.com"
# awesomebar_search = ["furniture360.search.awesomebar_results"]

# Permissions
# -----------
# Permissions evaluated in scripted ways

# permission_query_conditions = {
# 	"Event": "frappe.desk.doctype.event.event.get_permission_query_conditions",
# }
#
# has_permission = {
# 	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

# Document Events
# ---------------
# Hook on document methods and events

# doc_events = {
# 	"*": {
# 		"on_update": "method",
# 		"on_cancel": "method",
# 		"on_trash": "method"
# 	}
# }

# Scheduled Tasks
# ---------------

# scheduler_events = {
# 	"all": [
# 		"furniture360.tasks.all"
# 	],
# 	"daily": [
# 		"furniture360.tasks.daily"
# 	],
# 	"hourly": [
# 		"furniture360.tasks.hourly"
# 	],
# 	"weekly": [
# 		"furniture360.tasks.weekly"
# 	],
# 	"monthly": [
# 		"furniture360.tasks.monthly"
# 	],
# }

# Testing
# -------

# before_tests = "furniture360.install.before_tests"

# Extend DocType Class
# ------------------------------
#
# Specify custom mixins to extend the standard doctype controller.
# extend_doctype_class = {
# 	"Task": "furniture360.custom.task.CustomTaskMixin"
# }

# Overriding Methods
# ------------------------------
#
# override_whitelisted_methods = {
# 	"frappe.desk.doctype.event.event.get_events": "furniture360.event.get_events"
# }
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
# 	"Task": "furniture360.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["furniture360.utils.before_request"]
# after_request = ["furniture360.utils.after_request"]

# Job Events
# ----------
# before_job = ["furniture360.utils.before_job"]
# after_job = ["furniture360.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
# 	{
# 		"doctype": "{doctype_1}",
# 		"filter_by": "{filter_by}",
# 		"redact_fields": ["{field_1}", "{field_2}"],
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_2}",
# 		"filter_by": "{filter_by}",
# 		"partial": 1,
# 	},
# 	{
# 		"doctype": "{doctype_3}",
# 		"strict": False,
# 	},
# 	{
# 		"doctype": "{doctype_4}"
# 	}
# ]

# Authentication and authorization
# --------------------------------

# auth_hooks = [
# 	"furniture360.auth.validate"
# ]

# on_social_login = "furniture360.auth.on_social_login"

# Automatically update python controller files with type annotations for this app.
# export_python_type_annotations = True

# default_log_clearing_doctypes = {
# 	"Logging DocType Name": 30  # days to retain logs
# }

# Translation
# ------------
# List of apps whose translatable strings should be excluded from this app's translations.
# ignore_translatable_strings_from = []

