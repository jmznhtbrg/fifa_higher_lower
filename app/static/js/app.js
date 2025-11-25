(() => {
    const PLACEHOLDER_IMAGE = "/static/images/no_image.png";

    document.addEventListener("DOMContentLoaded", () => {
        initImageLoader();
        initGameView();
        initCustomMode();
    });

    function initImageLoader(root = document) {
        const images = root.querySelectorAll("img[data-img-src]");
        images.forEach((img) => {
            const target = img.dataset.imgSrc;
            if (!target) {
                img.src = PLACEHOLDER_IMAGE;
                img.dataset.loaded = PLACEHOLDER_IMAGE;
                return;
            }
            
            // Prevent re-loading if already loaded
            if (img.dataset.loaded === target) {
                return;
            }

            // If target is already placeholder, set immediately
            if (target === PLACEHOLDER_IMAGE || target === "/static/images/no_image.png") {
                img.src = PLACEHOLDER_IMAGE;
                img.dataset.loaded = PLACEHOLDER_IMAGE;
                return;
            }

            // Preload image before setting src to prevent flickering
            const loader = new Image();
            loader.referrerPolicy = "no-referrer";
            
            loader.onload = () => {
                // Only update if image hasn't changed
                if (img.dataset.imgSrc === target) {
                    img.src = target;
                    img.dataset.loaded = target;
                    img.style.opacity = "1";
                }
            };
            
            loader.onerror = () => {
                // Only update if image hasn't changed
                if (img.dataset.imgSrc === target) {
                    console.warn("Player image failed to load", target);
                    img.src = PLACEHOLDER_IMAGE;
                    img.dataset.loaded = PLACEHOLDER_IMAGE;
                    img.style.opacity = "1";
                }
            };
            
            // Set opacity during loading to prevent flicker
            img.style.opacity = "1";
            img.style.transition = "none";
            
            // Start loading
            loader.src = target;
        });
    }

    function initGameView() {
        const gameView = document.querySelector("[data-game-view]");
        if (!gameView) return;

        const vsIndicator = gameView.querySelector("[data-vs-indicator]");
        const vsIcon = vsIndicator?.querySelector(".vs-indicator-icon");
        const leftCard = gameView.querySelector('[data-player-card="left"]');
        const rightCard = gameView.querySelector('[data-player-card="right"]');
        initImageLoader(gameView);

        let feedback = null;
        const rawFeedback = gameView.dataset.feedback;
        if (rawFeedback) {
            try {
                feedback = JSON.parse(rawFeedback);
            } catch (error) {
                feedback = null;
            }
        }

        if (!feedback || !feedback.outcome) {
            return;
        }

        if (feedback.outcome === "correct") {
            setVsState("correct");
            triggerSlideAnimation();
        } else if (feedback.outcome === "incorrect" && gameView.dataset.gameOver === "true") {
            lockGameBoard();
            setVsState("wrong");
            if (rightCard) {
                rightCard.classList.add("is-shaking");
                setTimeout(() => rightCard.classList.remove("is-shaking"), 600);
            }
            setTimeout(() => {
                window.location.href = gameView.dataset.gameOverUrl || "/game-result";
            }, 900);
        }

        function setVsState(state) {
            if (!vsIndicator) return;
            vsIndicator.classList.remove("is-result", "is-correct", "is-wrong");
            if (state === "correct") {
                vsIndicator.classList.add("is-result", "is-correct");
                if (vsIcon) vsIcon.textContent = "✔";
            } else if (state === "wrong") {
                vsIndicator.classList.add("is-result", "is-wrong");
                if (vsIcon) vsIcon.textContent = "✕";
            }
        }

        function resetVsIndicator() {
            if (!vsIndicator) return;
            vsIndicator.classList.remove("is-result", "is-correct", "is-wrong");
        }

        function triggerSlideAnimation() {
            // Instant transition - no sliding animation
            if (vsIndicator) {
                vsIndicator.classList.add("is-pulsing");
                setTimeout(() => {
                    vsIndicator.classList.remove("is-pulsing");
                }, 100);
            }
            
            // Instant reset - no delays
            setTimeout(() => {
                resetVsIndicator();
            }, 150);
        }

        function promoteCards() {
            // Legacy function - keeping for backward compatibility
            if (leftCard) {
                leftCard.classList.add("card-promoted");
                setTimeout(() => leftCard.classList.remove("card-promoted"), 800);
            }
            if (rightCard) {
                rightCard.classList.add("card-new");
                setTimeout(() => rightCard.classList.remove("card-new"), 800);
            }
        }

        function lockGameBoard() {
            gameView.classList.add("game-view-locked");
            const buttons = gameView.querySelectorAll("button");
            buttons.forEach((btn) => {
                btn.disabled = true;
            });
        }
    }

    function initCustomMode() {
        const dataNode = document.getElementById("customModeData");
        if (!dataNode) return;

        let leaguesData = [];
        let preselected = [];
        try {
            leaguesData = JSON.parse(dataNode.dataset.countryLeagues || "[]");
            preselected = JSON.parse(dataNode.dataset.preselected || "[]");
        } catch (error) {
            console.warn("Failed to parse custom mode data", error);
            return;
        }

        const leagueMap = {};
        leaguesData.forEach((country) => {
            country.leagues.forEach((league) => {
                leagueMap[league.key] = {
                    label: league.label,
                    country: country.country,
                    countrySlug: country.slug,
                    count: league.count,
                };
            });
        });

        const countrySelect = document.querySelector("[data-country-select]");
        const leagueContainer = document.querySelector("[data-league-container]");
        const summaryContainer = document.querySelector("[data-selection-summary]");
        const submitButton = document.querySelector("[data-custom-submit]");
        const minRatingInput = document.querySelector("[data-min-rating]");
        const requirementsSection = document.querySelector("[data-custom-requirements]");
        const ratingDisplay = document.querySelector("[data-rating-display]");
        const playerCountDisplay = document.querySelector("[data-player-count-display]");
        const selectedLeagues = new Set();
        const form = dataNode.closest("form");

        preselected.forEach((key) => {
            if (leagueMap[key]) {
                selectedLeagues.add(key);
            }
        });

        if (minRatingInput) {
            minRatingInput.addEventListener("input", updatePlayerCount);
        }

        updateSummary();
        updateSubmitState();
        updatePlayerCount();

        if (countrySelect) {
            const initialCountry = preselected.length
                ? leagueMap[preselected[0]]?.countrySlug
                : "";
            if (initialCountry) {
                countrySelect.value = initialCountry;
                renderLeagues(initialCountry);
            }

            countrySelect.addEventListener("change", (event) => {
                renderLeagues(event.target.value);
            });
        }

        function renderLeagues(countrySlug) {
            if (!leagueContainer) return;
            leagueContainer.innerHTML = "";

            if (!countrySlug) {
                leagueContainer.innerHTML =
                    '<p class="text-white-50 small mb-0">Select a country to see leagues.</p>';
                return;
            }

            const country = leaguesData.find((c) => c.slug === countrySlug);
            if (!country || !country.leagues.length) {
                leagueContainer.innerHTML =
                    '<p class="text-white-50 small mb-0">No leagues available for this country.</p>';
                return;
            }

            const wrapper = document.createElement("div");
            wrapper.className = "league-options-grid";

            country.leagues.forEach((league) => {
                const label = document.createElement("label");
                label.className = "league-option";

                const checkbox = document.createElement("input");
                checkbox.type = "checkbox";
                checkbox.name = "leagues";
                checkbox.value = league.key;
                checkbox.checked = selectedLeagues.has(league.key);

                checkbox.addEventListener("change", () => {
                    if (checkbox.checked) {
                        selectedLeagues.add(league.key);
                    } else {
                        selectedLeagues.delete(league.key);
                    }
                    updateSummary();
                    updateSubmitState();
                    updatePlayerCount();
                });

                const text = document.createElement("span");
                text.textContent = league.label;

                const count = document.createElement("span");
                count.className = "league-option-count";
                count.textContent = league.count
                    ? `${league.count} players`
                    : "No data";

                label.appendChild(checkbox);
                label.appendChild(text);
                label.appendChild(count);
                wrapper.appendChild(label);
            });

            leagueContainer.appendChild(wrapper);
        }

        function updateSummary() {
            if (!summaryContainer) return;
            summaryContainer.innerHTML = "";

            if (!selectedLeagues.size) {
                summaryContainer.innerHTML =
                    '<p class="text-white-50 small mb-0">No leagues selected yet.</p>';
                syncHiddenInputs();
                return;
            }

            selectedLeagues.forEach((key) => {
                const data = leagueMap[key];
                if (!data) return;
                const pill = document.createElement("span");
                pill.className = "selected-leagues-pill";
                pill.textContent = `${data.country}: ${data.label}`;

                const remove = document.createElement("button");
                remove.type = "button";
                remove.setAttribute("aria-label", `Remove ${data.label}`);
                remove.textContent = "×";
                remove.addEventListener("click", () => {
                    selectedLeagues.delete(key);
                    const checkbox = document.querySelector(
                        `.league-option input[value="${key}"]`
                    );
                    if (checkbox) checkbox.checked = false;
                    updateSummary();
                    updateSubmitState();
                    updatePlayerCount();
                });

                pill.appendChild(remove);
                summaryContainer.appendChild(pill);
            });
            syncHiddenInputs();
        }

        function updateSubmitState() {
            if (!submitButton) return;
            submitButton.disabled = selectedLeagues.size === 0;
        }

        function syncHiddenInputs() {
            if (!form) return;
            let hidden = form.querySelector("[data-hidden-leagues]");
            if (!hidden) {
                hidden = document.createElement("div");
                hidden.dataset.hiddenLeagues = "true";
                hidden.style.display = "none";
                form.appendChild(hidden);
            }

            hidden.querySelectorAll('input[name="leagues"]').forEach((input) => {
                if (!selectedLeagues.has(input.value)) {
                    input.remove();
                }
            });

            selectedLeagues.forEach((key) => {
                if (!hidden.querySelector(`input[value="${key}"]`)) {
                    const input = document.createElement("input");
                    input.type = "hidden";
                    input.name = "leagues";
                    input.value = key;
                    hidden.appendChild(input);
                }
            });
        }

        function updatePlayerCount() {
            if (!requirementsSection || !playerCountDisplay || !ratingDisplay) return;

            const totalPlayers = Array.from(selectedLeagues).reduce((sum, key) => {
                const league = leagueMap[key];
                return sum + (league ? (league.count || 0) : 0);
            }, 0);

            const minRating = minRatingInput ? parseInt(minRatingInput.value) || 0 : 0;

            if (selectedLeagues.size > 0) {
                requirementsSection.style.display = "block";
                ratingDisplay.textContent = minRating > 0 ? `≥ ${minRating}` : "≥ 0";
                playerCountDisplay.textContent = totalPlayers;
            } else {
                requirementsSection.style.display = "none";
            }
        }
    }
})();

