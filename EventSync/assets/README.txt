This folder is reserved for optional static assets (icons, logos, images)
that the EventSync GUI could load in the future - for example a window icon
via tk.PhotoImage or self.iconphoto().

The application does not require any file here to run: all dashboards use
plain Tkinter/ttk widgets, colours and fonts defined in config.py, so
EventSync works out of the box even with this folder empty.
