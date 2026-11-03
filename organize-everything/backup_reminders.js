function run() {
    var app = Application("Reminders");
    var lines = [];
    lines.push("# Reminders Backup — " + new Date().toISOString());
    lines.push("");

    app.lists().forEach(function(list) {
        lines.push("## " + list.name());
        lines.push("");

        var reminders = list.reminders();
        if (reminders.length === 0) {
            lines.push("_No reminders in this list._");
            lines.push("");
        } else {
            reminders.forEach(function(reminder) {
                var name = reminder.name() || "(no name)";
                var completed = reminder.completed() ? "[x]" : "[ ]";
                var due = reminder.dueDate() ? reminder.dueDate().toISOString() : "(no due date)";
                var body = reminder.body() ? reminder.body().replace(/\n/g, " ") : "";
                var priority = reminder.priority() || 0;

                lines.push("- " + completed + " " + name);
                lines.push("  - Due: " + due);
                if (body) lines.push("  - Notes: " + body);
                lines.push("  - Priority: " + priority);
                lines.push("");
            });
        }
    });

    return lines.join("\n");
}
