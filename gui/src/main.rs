use eframe::egui::{self, RichText};

#[derive(Clone, Copy, Debug, PartialEq, Eq, Default)]
enum Page {
    #[default]
    Overview,
    Setup,
    Registry,
    Apps,
    Backups,
    Batch,
    About,
}

impl Page {
    const WORKSPACES: [Self; 6] = [
        Self::Overview,
        Self::Setup,
        Self::Registry,
        Self::Apps,
        Self::Backups,
        Self::Batch,
    ];

    fn title(self) -> &'static str {
        match self {
            Self::Overview => "Overview",
            Self::Setup => "Setup",
            Self::Registry => "Registry",
            Self::Apps => "Apps",
            Self::Backups => "Backups",
            Self::Batch => "Batch processing",
            Self::About => "About",
        }
    }

    fn description(self) -> &'static str {
        match self {
            Self::Overview => "A desktop home for Windows Tweaks.",
            Self::Setup => "Manage first-run choices and preferences.",
            Self::Registry => "Review registry tweaks and their configured values.",
            Self::Apps => "Review installed AppX packages and selections.",
            Self::Backups => "Inspect and restore registry backups.",
            Self::Batch => "A future workspace for bulk and batch workflows.",
            Self::About => "About this desktop application.",
        }
    }
}

#[derive(Default)]
struct TweaksApp {
    page: Page,
}

impl TweaksApp {
    fn show(&mut self, ctx: &egui::Context) {
        egui::TopBottomPanel::top("menu_bar").show(ctx, |ui| {
            egui::MenuBar::new().ui(ui, |ui| {
                ui.menu_button("File", |ui| {
                    if ui.button("Exit").clicked() {
                        ctx.send_viewport_cmd(egui::ViewportCommand::Close);
                    }
                });
                ui.menu_button("View", |ui| {
                    for page in Page::WORKSPACES {
                        if ui
                            .selectable_label(self.page == page, page.title())
                            .clicked()
                        {
                            self.page = page;
                            ui.close();
                        }
                    }
                });
                ui.menu_button("Help", |ui| {
                    if ui.button("About").clicked() {
                        self.page = Page::About;
                        ui.close();
                    }
                });
            });
        });

        egui::SidePanel::left("navigation")
            .exact_width(210.0)
            .resizable(false)
            .show(ctx, |ui| {
                ui.add_space(12.0);
                ui.heading("Windows Tweaks");
                ui.label(RichText::new("DESKTOP PREVIEW").small().weak());
                ui.add_space(20.0);
                ui.label(RichText::new("WORKSPACES").small().weak());
                ui.add_space(6.0);
                for page in Page::WORKSPACES {
                    if ui
                        .selectable_label(self.page == page, page.title())
                        .clicked()
                    {
                        self.page = page;
                    }
                }
                ui.separator();
                if ui
                    .selectable_label(self.page == Page::About, "About")
                    .clicked()
                {
                    self.page = Page::About;
                }
                ui.add_space(18.0);
                ui.label(RichText::new("Preview only").strong());
                ui.label(RichText::new("No system changes are made.").small().weak());
            });

        egui::CentralPanel::default().show(ctx, |ui| {
            egui::ScrollArea::vertical().show(ui, |ui| {
                ui.add_space(20.0);
                ui.heading(self.page.title());
                ui.add_space(4.0);
                ui.label(self.page.description());
                ui.add_space(24.0);
                ui.separator();
                ui.add_space(16.0);
                match self.page {
                    Page::Overview => {
                        ui.heading("Welcome");
                        ui.add_space(8.0);
                        ui.label("Use the navigation to explore the planned workspaces.");
                        ui.add_space(12.0);
                        ui.label(
                            "This is an early interface preview. It is not connected to the \
                                  Windows Tweaks service and cannot inspect or modify your system.",
                        );
                    }
                    Page::About => {
                        ui.heading("Desktop preview");
                        ui.add_space(8.0);
                        ui.label("Built with Rust and egui.");
                        ui.label(
                            "The existing CLI remains the supported way to use Windows Tweaks.",
                        );
                    }
                    _ => {
                        ui.heading("Not available yet");
                        ui.add_space(8.0);
                        ui.label(
                            "This workspace is a placeholder. Its workflow and service \
                                  integration have not been implemented.",
                        );
                    }
                }
            });
        });
    }
}

impl eframe::App for TweaksApp {
    fn update(&mut self, ctx: &egui::Context, _frame: &mut eframe::Frame) {
        self.show(ctx);
    }
}

fn main() -> eframe::Result {
    let options = eframe::NativeOptions {
        viewport: egui::ViewportBuilder::default()
            .with_inner_size([1000.0, 660.0])
            .with_min_inner_size([720.0, 480.0]),
        ..Default::default()
    };
    eframe::run_native(
        "Windows Tweaks",
        options,
        Box::new(|_| Ok(Box::<TweaksApp>::default())),
    )
}

#[cfg(test)]
mod tests {
    use super::*;

    fn frame(
        ctx: &egui::Context,
        app: &mut TweaksApp,
        events: Vec<egui::Event>,
    ) -> egui::FullOutput {
        ctx.run(
            egui::RawInput {
                screen_rect: Some(egui::Rect::from_min_size(
                    egui::Pos2::ZERO,
                    egui::vec2(1000.0, 660.0),
                )),
                focused: true,
                events,
                ..Default::default()
            },
            |ctx| app.show(ctx),
        )
    }

    fn find_text(output: &egui::FullOutput, text: &str, max_x: f32) -> egui::Pos2 {
        output
            .shapes
            .iter()
            .find_map(|clipped| match &clipped.shape {
                egui::Shape::Text(shape)
                    if shape.galley.job.text == text && shape.pos.x < max_x =>
                {
                    Some(shape.pos + shape.galley.rect.center().to_vec2())
                }
                _ => None,
            })
            .unwrap_or_else(|| panic!("Text not found: {text}"))
    }

    fn find_topmost_text(output: &egui::FullOutput, text: &str) -> egui::Pos2 {
        output
            .shapes
            .iter()
            .filter_map(|clipped| match &clipped.shape {
                egui::Shape::Text(shape) if shape.galley.job.text == text => {
                    Some(shape.pos + shape.galley.rect.center().to_vec2())
                }
                _ => None,
            })
            .min_by(|a, b| a.y.total_cmp(&b.y))
            .unwrap_or_else(|| panic!("Text not found: {text}"))
    }

    fn click(ctx: &egui::Context, app: &mut TweaksApp, pos: egui::Pos2) -> egui::FullOutput {
        let pointer = |pressed| egui::Event::PointerButton {
            pos,
            button: egui::PointerButton::Primary,
            pressed,
            modifiers: egui::Modifiers::NONE,
        };
        frame(ctx, app, vec![egui::Event::PointerMoved(pos)]);
        frame(ctx, app, vec![pointer(true)]);
        frame(ctx, app, vec![pointer(false)])
    }

    #[test]
    fn sidebar_navigation_shows_placeholder_workspaces() {
        let ctx = egui::Context::default();
        let mut app = TweaksApp::default();
        let mut output = frame(&ctx, &mut app, vec![]);
        for page in [
            Page::Setup,
            Page::Registry,
            Page::Apps,
            Page::Backups,
            Page::Batch,
        ] {
            let pos = find_text(&output, page.title(), 210.0);
            output = click(&ctx, &mut app, pos);
            assert_eq!(app.page, page);
            find_text(&output, "Not available yet", f32::INFINITY);
        }
        let pos = find_text(&output, "Overview", 210.0);
        output = click(&ctx, &mut app, pos);
        assert_eq!(app.page, Page::Overview);
        find_text(&output, "Welcome", f32::INFINITY);
    }

    #[test]
    fn menus_navigate_and_exit() {
        let ctx = egui::Context::default();
        let mut app = TweaksApp::default();
        let mut output = frame(&ctx, &mut app, vec![]);
        let pos = find_topmost_text(&output, "View");
        click(&ctx, &mut app, pos);
        output = frame(&ctx, &mut app, vec![]);
        let pos = find_topmost_text(&output, "Registry");
        assert!(pos.x > 40.0);
        output = click(&ctx, &mut app, pos);
        assert_eq!(app.page, Page::Registry);

        let pos = find_topmost_text(&output, "Help");
        click(&ctx, &mut app, pos);
        output = frame(&ctx, &mut app, vec![]);
        let pos = find_topmost_text(&output, "About");
        assert!(pos.x > 80.0);
        click(&ctx, &mut app, pos);
        assert_eq!(app.page, Page::About);

        let ctx = egui::Context::default();
        let mut app = TweaksApp::default();
        output = frame(&ctx, &mut app, vec![]);
        let pos = find_topmost_text(&output, "File");
        click(&ctx, &mut app, pos);
        output = frame(&ctx, &mut app, vec![]);
        let pos = find_topmost_text(&output, "Exit");
        output = click(&ctx, &mut app, pos);
        let root = output.viewport_output.get(&egui::ViewportId::ROOT).unwrap();
        assert!(root
            .commands
            .iter()
            .any(|command| matches!(command, egui::ViewportCommand::Close)));
    }
}
