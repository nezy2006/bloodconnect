document.addEventListener("DOMContentLoaded", function () {

    function dismissToast(toast) {
        if (!toast) return;
        toast.classList.add("fade-out");
        setTimeout(function () { toast.remove(); }, 400);
    }

    function showToast(message, category) {
        var container = document.getElementById("toastContainer");
        if (!container) return;
        var toast = document.createElement("div");
        toast.className = "toast toast-" + (category || "info");
        var span = document.createElement("span");
        span.className = "toast-message";
        span.textContent = message;
        var closeBtn = document.createElement("button");
        closeBtn.className = "toast-close";
        closeBtn.setAttribute("aria-label", "Dismiss");
        closeBtn.innerHTML = "&times;";
        closeBtn.addEventListener("click", function () { dismissToast(toast); });
        toast.appendChild(span);
        toast.appendChild(closeBtn);
        container.appendChild(toast);
        setTimeout(function () { dismissToast(toast); }, 4000);
    }

    document.querySelectorAll(".toast-close").forEach(function (btn) {
        btn.addEventListener("click", function () { dismissToast(btn.closest(".toast")); });
    });
    document.querySelectorAll(".toast").forEach(function (toast) {
        setTimeout(function () { dismissToast(toast); }, 4000);
    });

    var navbar = document.getElementById("siteNavbar");
    if (navbar) {
        var updateNavShadow = function () {
            navbar.classList.toggle("scrolled", window.scrollY > 8);
        };
        window.addEventListener("scroll", updateNavShadow);
        updateNavShadow();
    }

    var hamburgerBtn = document.getElementById("hamburgerBtn");
    var navLinks = document.getElementById("navLinks");
    if (hamburgerBtn && navLinks) {
        hamburgerBtn.addEventListener("click", function () {
            var isOpen = navLinks.classList.toggle("open");
            hamburgerBtn.classList.toggle("open", isOpen);
            hamburgerBtn.setAttribute("aria-expanded", isOpen ? "true" : "false");
        });
        navLinks.querySelectorAll("a").forEach(function (link) {
            link.addEventListener("click", function () {
                navLinks.classList.remove("open");
                hamburgerBtn.classList.remove("open");
                hamburgerBtn.setAttribute("aria-expanded", "false");
            });
        });
    }

    document.querySelectorAll("form[novalidate]").forEach(function (form) {
        form.addEventListener("submit", function (e) {
            var valid = true;
            form.querySelectorAll("[required]").forEach(function (field) {
                var errorSpan = field.closest(".form-group") ? field.closest(".form-group").querySelector(".field-error") : null;
                if (!field.value || !field.value.trim()) {
                    valid = false;
                    field.classList.add("invalid");
                    if (errorSpan) errorSpan.textContent = "This field is required.";
                } else {
                    field.classList.remove("invalid");
                    if (errorSpan && errorSpan.dataset.server !== "true") errorSpan.textContent = "";
                }
            });
            if (!valid) {
                e.preventDefault();
                return;
            }
            var submitBtn = form.querySelector('button[type="submit"]');
            if (submitBtn && !submitBtn.classList.contains("loading")) {
                submitBtn.classList.add("loading");
                submitBtn.disabled = true;
            }
        });

        form.querySelectorAll("[required]").forEach(function (field) {
            field.addEventListener("input", function () {
                var errorSpan = field.closest(".form-group") ? field.closest(".form-group").querySelector(".field-error") : null;
                if (field.value && field.value.trim()) {
                    field.classList.remove("invalid");
                    if (errorSpan) errorSpan.textContent = "";
                }
            });
        });
    });

    document.querySelectorAll(".accordion-item").forEach(function (item) {
        var header = item.querySelector(".accordion-header");
        header.addEventListener("click", function () {
            var wasOpen = item.classList.contains("open");
            item.parentElement.querySelectorAll(".accordion-item").forEach(function (i) {
                i.classList.remove("open");
            });
            if (!wasOpen) item.classList.add("open");
        });
    });

    document.querySelectorAll(".collapsible-header").forEach(function (header) {
        header.addEventListener("click", function () {
            var card = header.closest(".collapsible-card");
            if (card) card.classList.toggle("open");
        });
    });

    var filterBar = document.getElementById("unitFilterBar");
    var unitsGrid = document.getElementById("unitsGrid");
    if (filterBar && unitsGrid) {
        filterBar.querySelectorAll(".filter-btn").forEach(function (btn) {
            btn.addEventListener("click", function () {
                filterBar.querySelectorAll(".filter-btn").forEach(function (b) { b.classList.remove("active"); });
                btn.classList.add("active");
                var province = btn.dataset.province;
                unitsGrid.querySelectorAll(".unit-card").forEach(function (card) {
                    if (province === "all" || card.dataset.province === province) {
                        card.style.display = "";
                    } else {
                        card.style.display = "none";
                    }
                });
            });
        });
    }

    var bloodPillGrid = document.getElementById("bloodPillGrid");
    if (bloodPillGrid) {
        var bloodHidden = document.getElementById("blood_type");
        bloodPillGrid.querySelectorAll(".blood-pill").forEach(function (pill) {
            pill.addEventListener("click", function () {
                bloodPillGrid.querySelectorAll(".blood-pill").forEach(function (p) { p.classList.remove("selected"); });
                pill.classList.add("selected");
                if (bloodHidden) bloodHidden.value = pill.dataset.value;
            });
        });
    }

    var urgencyCards = document.getElementById("urgencyCards");
    if (urgencyCards) {
        var urgencyHidden = document.getElementById("urgency");
        urgencyCards.querySelectorAll(".urgency-card").forEach(function (card) {
            card.addEventListener("click", function () {
                urgencyCards.querySelectorAll(".urgency-card").forEach(function (c) { c.classList.remove("selected"); });
                card.classList.add("selected");
                if (urgencyHidden) urgencyHidden.value = card.dataset.value;
            });
        });
    }

    document.querySelectorAll(".password-toggle").forEach(function (btn) {
        btn.addEventListener("click", function () {
            var input = document.getElementById(btn.dataset.target);
            if (!input) return;
            if (input.type === "password") {
                input.type = "text";
                btn.textContent = "Hide";
            } else {
                input.type = "password";
                btn.textContent = "Show";
            }
        });
    });

    var pwInput = document.getElementById("password");
    var strengthFill = document.getElementById("passwordStrengthFill");
    var strengthLabel = document.getElementById("passwordStrengthLabel");
    if (pwInput && strengthFill && strengthLabel) {
        pwInput.addEventListener("input", function () {
            var val = pwInput.value;
            var score = 0;
            if (val.length >= 6) score++;
            if (val.length >= 10) score++;
            if (/[A-Z]/.test(val) && /[a-z]/.test(val)) score++;
            if (/[0-9]/.test(val)) score++;
            if (/[^A-Za-z0-9]/.test(val)) score++;

            var pct = 0, label = "", color = "#CC0000";
            if (val.length > 0) {
                pct = Math.min(100, (score / 5) * 100);
                if (score >= 4) { label = "Strong"; color = "#16A34A"; }
                else if (score >= 2) { label = "Medium"; color = "#D97706"; }
                else { label = "Weak"; color = "#CC0000"; }
            }
            strengthFill.style.width = pct + "%";
            strengthFill.style.background = color;
            strengthLabel.textContent = label;
        });
    }

    function animateCounter(el) {
        var target = parseFloat((el.dataset.countTarget || "0").replace(/,/g, ""));
        var duration = 1400;
        var startTime = null;
        function step(ts) {
            if (!startTime) startTime = ts;
            var progress = Math.min((ts - startTime) / duration, 1);
            var value = Math.floor(progress * target);
            el.textContent = value.toLocaleString();
            if (progress < 1) requestAnimationFrame(step);
            else el.textContent = target.toLocaleString();
        }
        requestAnimationFrame(step);
    }

    if ("IntersectionObserver" in window) {
        var counterObserver = new IntersectionObserver(function (entries) {
            entries.forEach(function (entry) {
                if (entry.isIntersecting && !entry.target.dataset.counted) {
                    entry.target.dataset.counted = "true";
                    animateCounter(entry.target);
                    counterObserver.unobserve(entry.target);
                }
            });
        }, { threshold: 0.4 });
        document.querySelectorAll("[data-count-target]").forEach(function (el) {
            counterObserver.observe(el);
        });
    } else {
        document.querySelectorAll("[data-count-target]").forEach(function (el) {
            el.textContent = el.dataset.countTarget;
        });
    }

    document.querySelectorAll(".flip-card").forEach(function (card) {
        card.addEventListener("click", function () {
            card.classList.toggle("flipped");
        });
    });

    function initUnitsMap(el) {
        if (typeof L === "undefined") return;
        var lat = parseFloat(el.dataset.lat || "-1.9441");
        var lng = parseFloat(el.dataset.lng || "30.0619");
        var zoom = parseInt(el.dataset.zoom || "12", 10);
        var map = L.map(el.id).setView([lat, lng], zoom);

        L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
            maxZoom: 19,
            attribution: "&copy; OpenStreetMap contributors"
        }).addTo(map);

        fetch("/api/units")
            .then(function (res) { return res.json(); })
            .then(function (units) {
                units.forEach(function (u) {
                    var stock = (u.stock || "medium").toLowerCase();
                    var isActive = (u.status || "Active").toLowerCase() === "active";
                    var iconHtml =
                        '<div class="unit-marker stock-' + stock + '">' +
                        (isActive ? '<div class="marker-pulse"></div>' : "") +
                        '<div class="marker-core"></div></div>';
                    var icon = L.divIcon({ html: iconHtml, className: "", iconSize: [22, 22], iconAnchor: [11, 11] });
                    var marker = L.marker([u.lat, u.lng], { icon: icon }).addTo(map);
                    var stockLabel = stock.charAt(0).toUpperCase() + stock.slice(1);
                    var popupHtml =
                        "<b>" + u.name + "</b><br>" +
                        (u.location ? u.location + "<br>" : "") +
                        'Blood Stock: <span class="popup-stock ' + stock + '">' + stockLabel + "</span><br>" +
                        "Status: " + (u.status || "Active") +
                        (u.updated ? "<br><small>Updated: " + u.updated + "</small>" : "");
                    marker.bindPopup(popupHtml);
                });
            })
            .catch(function () {
                showToast("Could not load live unit locations.", "error");
            });

        return map;
    }

    document.querySelectorAll(".leaflet-map").forEach(function (el) {
        initUnitsMap(el);
    });

    document.querySelectorAll(".js-coming-form").forEach(function (form) {
        form.addEventListener("submit", function (e) {
            e.preventDefault();
            var btn = form.querySelector('button[type="submit"]');
            var originalText = btn ? btn.textContent : "";
            if (btn) { btn.disabled = true; btn.textContent = "Confirming..."; }

            fetch(form.action, {
                method: "POST",
                headers: { "X-Requested-With": "XMLHttpRequest", "Accept": "application/json" }
            })
                .then(function (res) { return res.json(); })
                .then(function (data) {
                    if (!data.ok) {
                        showToast(data.error || "Something went wrong.", "error");
                        if (btn) { btn.disabled = false; btn.textContent = originalText; }
                        return;
                    }
                    showToast("Thank you! You earned " + 10 + " points for responding.", "success");

                    var row = form.closest(".matched-request-row");
                    if (row) row.remove();

                    var pointsEl = document.getElementById("donorPointsValue");
                    if (pointsEl) pointsEl.textContent = data.points + " pts";

                    var pointsStatEl = document.getElementById("donorPointsStat");
                    if (pointsStatEl) pointsStatEl.textContent = data.points;

                    var donationCountEl = document.getElementById("donorDonationCount");
                    if (donationCountEl) donationCountEl.textContent = data.donation_count;

                    var progressFill = document.getElementById("progressBarFill");
                    if (progressFill) progressFill.style.width = data.progress_pct + "%";

                    var progressLabel = document.getElementById("progressLabelText");
                    if (progressLabel) {
                        progressLabel.textContent = data.next_badge
                            ? data.progress_pct + "% to your " + data.next_badge + " badge (" + data.threshold + " donations)"
                            : "You've earned every badge. Amazing work!";
                    }

                    (data.earned_badges || []).forEach(function (name) {
                        var badgeEl = document.querySelector('.badge-card[data-badge="' + name + '"]');
                        if (badgeEl) {
                            badgeEl.classList.add("earned");
                            badgeEl.classList.remove("locked");
                        }
                    });
                })
                .catch(function () {
                    showToast("Network error. Please try again.", "error");
                    if (btn) { btn.disabled = false; btn.textContent = originalText; }
                });
        });
    });

    document.querySelectorAll(".message-item.unread").forEach(function (item) {
        item.addEventListener("click", function () {
            var id = item.dataset.messageId;
            if (!id) return;
            fetch("/messages/read/" + id, {
                method: "POST",
                headers: { "X-Requested-With": "XMLHttpRequest" }
            })
                .then(function (res) { return res.json(); })
                .then(function (data) {
                    if (!data.ok) return;
                    item.classList.remove("unread");
                    var badge = document.querySelector(".nav-badge");
                    if (badge) {
                        if (data.unread_count > 0) badge.textContent = data.unread_count;
                        else badge.remove();
                    }
                })
                .catch(function () {});
        });
    });

    var adminLinks = document.querySelectorAll(".admin-sidebar-link[data-tab]");
    if (adminLinks.length) {
        var activateTab = function (tab) {
            adminLinks.forEach(function (l) { l.classList.toggle("active", l.dataset.tab === tab); });
            document.querySelectorAll(".admin-tab-panel").forEach(function (panel) {
                panel.classList.toggle("active", panel.id === "tab-" + tab);
            });
        };
        adminLinks.forEach(function (link) {
            link.addEventListener("click", function () {
                activateTab(link.dataset.tab);
                history.replaceState(null, "", "#" + link.dataset.tab);
            });
        });
        var initialTab = window.location.hash ? window.location.hash.slice(1) : null;
        if (initialTab && document.querySelector('.admin-sidebar-link[data-tab="' + initialTab + '"]')) {
            activateTab(initialTab);
        }
    }

    document.querySelectorAll(".js-message-donor").forEach(function (btn) {
        btn.addEventListener("click", function () {
            var id = btn.dataset.donorId;
            var link = document.querySelector('.admin-sidebar-link[data-tab="messages"]');
            if (link) link.click();
            var select = document.getElementById("composeDonorSelect");
            if (select) select.value = id;
        });
    });

    var composeForm = document.getElementById("composeMessageForm");
    if (composeForm) {
        composeForm.addEventListener("submit", function (e) {
            var select = composeForm.querySelector("#composeDonorSelect");
            if (select && select.value) {
                composeForm.action = "/admin/message/" + select.value;
            } else {
                e.preventDefault();
                showToast("Please select a donor.", "error");
            }
        });
    }

});
