# UI Specification

## Layout

ProspectSift is a compact data workspace. Desktop uses a 254px fixed sidebar,
a 48px page header, a 46px view toolbar, and content that begins immediately
below the toolbar. The main surface is white and flat. Dividers, alignment, and
type hierarchy define structure; large cards, dashboard widgets, gradients,
decorative charts, and elevated panels do not.

## Navigation

The main sidebar begins with Workspace/Chat modes and a contextual primary action.
Workspace contains Prospects, Analyze, and Runs. Chat replaces that list with
recent conversations. Support, Settings, API, the local account menu, Intake
attribution, and version sit at the bottom. Items are 32-36px high with small line
icons and a neutral active background.

Settings is a separate navigation mode using the same 254px rail. Its header
returns to Prospects. Sections are General, Research fields, Providers, and Data.
Support, API, GitHub, account, attribution, and version remain available at the
bottom. Mobile and tablet use the same navigation in a drawer.

## Tables

Prospects and Runs are table-first pages. A thin page header contains the title
and primary action. A second toolbar contains the active view, count, search,
filters, sort, and column controls. The table fills the available width with a
sticky header and 40px rows. Cells use subtle horizontal and vertical dividers.
Domains are neutral pills; scores and categories use compact semantic badges.
Rows support selection, sorting, filtering, contextual actions, and detail
navigation. Empty states stay inside the table area without replacing the app
shell or toolbar.

## Settings

Settings pages use a thin breadcrumb header and a centered 760-820px content
column. Sections are unframed and separated vertically. Provider configuration
is expressed as horizontal rows with identity, status, priority, and actions.
Provider detail forms use 36-40px controls, 6px radii, one-pixel borders, no
shadow, labels above fields, concise help, and inline errors. Secret values are
password inputs and are never returned in full after saving.

## Components

Shared Jinja components are AppShell, MainSidebar, SettingsSidebar, TopHeader,
ViewToolbar, DataTable, PageHeader, SettingsLayout, SettingsSection,
SettingsRow, Button, IconButton, TextInput, SecretInput, Select, Checkbox,
StatusBadge, EmptyState, Dropdown, Modal, Toast, and Tooltip. Components use
the centralized palette and spacing tokens; templates do not hardcode colors.

## Responsive

Desktop prioritizes density. Tablet collapses the sidebar, allows the toolbar
to wrap, and hides lower-priority columns. Mobile uses a drawer, keeps the
topbar and primary action visible, and converts table rows into structured
records without page-level horizontal scrolling. Settings keeps its complete
navigation in the drawer.

## States

Every route preserves navigation and page context in loading, empty, success,
warning, error, disabled, not-configured, connection-failed, and partial-result
states. Focus is visible, status never depends on color alone, asynchronous
feedback uses `aria-live`, dialogs close with Escape, and reduced motion is
respected.
