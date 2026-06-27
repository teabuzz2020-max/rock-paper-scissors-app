const playerForm = document.getElementById("playerForm");
const playerNameInput = document.getElementById("playerName");
const submitNameButton = document.getElementById("submitName");
const gameArea = document.getElementById("gameArea");
const buttons = document.querySelectorAll("button[data-choice]");
const status = document.getElementById("status");
const score = document.getElementById("score");
const dailyScore = document.getElementById("dailyScore");
let currentPlayer = "";

function formatStats(stats) {
    return `Total — Wins: ${stats.total_wins}, Losses: ${stats.total_losses}, Draws: ${stats.total_draws}`;
}

function formatDailyStats(stats) {
    return `Today (${stats.today_date}) — Wins: ${stats.today_wins}, Losses: ${stats.today_losses}, Draws: ${stats.today_draws}`;
}

async function loadPlayer(name) {
    try {
        const response = await fetch("/api/player", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ name }),
        });
        const data = await response.json();
        if (!response.ok) {
            status.textContent = data.error || "Unable to load player.";
            return null;
        }
        return data;
    } catch (error) {
        status.textContent = "Unable to reach the server.";
        return null;
    }
}

async function playChoice(choice) {
    if (!currentPlayer) {
        status.textContent = "Please enter your name first.";
        return;
    }

    status.textContent = "Waiting for the computer...";
    try {
        const response = await fetch("/api/play", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ name: currentPlayer, choice }),
        });
        const data = await response.json();

        if (!response.ok) {
            status.textContent = data.error || "Something went wrong.";
            return;
        }

        if (data.result === "win") {
            status.textContent = `You win! ${data.player} beats ${data.computer}.`;
        } else if (data.result === "lose") {
            status.textContent = `You lose! ${data.computer} beats ${data.player}.`;
        } else {
            status.textContent = `It's a draw! You both chose ${data.player}.`;
        }

        score.textContent = formatStats(data.stats);
        dailyScore.textContent = formatDailyStats(data.stats);
    } catch (error) {
        status.textContent = "Unable to reach the server.";
    }
}

submitNameButton.addEventListener("click", async () => {
    const name = playerNameInput.value.trim();
    if (!name) {
        status.textContent = "Please enter a name.";
        return;
    }

    const playerData = await loadPlayer(name);
    if (!playerData) {
        return;
    }

    currentPlayer = name;
    playerForm.classList.add("hidden");
    gameArea.classList.remove("hidden");
    status.textContent = `Welcome, ${currentPlayer}! Make your first move.`;
    score.textContent = formatStats(playerData);
    dailyScore.textContent = formatDailyStats(playerData);
});

buttons.forEach((button) => {
    button.addEventListener("click", () => {
        const choice = button.dataset.choice;
        playChoice(choice);
    });
});
