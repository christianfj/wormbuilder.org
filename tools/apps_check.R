suppressPackageStartupMessages(library(chromote))
# Headless-Chrome check of the three live apps through https://apps.wormbuilder.org (needs R with chromote and Google Chrome): Rscript tools/apps_check.R
base <- "https://apps.wormbuilder.org"
out <- file.path(tempdir(), "shots_apps"); dir.create(out, showWarnings = FALSE)
b <- ChromoteSession$new(width = 1300, height = 1000)
errors <- character(0); b$Runtime$exceptionThrown(function(x) errors <<- c(errors, x$exceptionDetails$text))
ev <- function(js) b$Runtime$evaluate(js, returnByValue = TRUE)$result$value
fails <- 0
check <- function(ok, what) { cat(if (isTRUE(ok)) "PASS  " else "FAIL  ", what, "\n", sep = ""); if (!isTRUE(ok)) fails <<- fails + 1 }
wait_for <- function(js, secs = 40) { t0 <- Sys.time(); while (as.numeric(Sys.time() - t0, units = "secs") < secs) { if (isTRUE(ev(js))) return(TRUE); Sys.sleep(1) }; FALSE }
open <- function(path) { b$Page$navigate(paste0(base, path)); wait_for("!!(window.Shiny && Shiny.shinyapp && Shiny.shinyapp.isConnected())", 60) }
shot <- function(n) b$screenshot(file.path(out, paste0(n, ".png")), selector = "body", scale = 0.5)

# PATC: the page loads over a live websocket, the preloaded sequence is calculated again
check(open("/patc/"), "PATC: page loads and the Shiny connection (websocket) is up")
Sys.sleep(8)   # the app sets itself up for a few seconds after connecting; a person does not click within a second
check(grepl("PATC", ev("document.title")), paste0("PATC: title '", ev("document.title"), "'"))
invisible(ev("$('#action2').click(); true")); ok <- wait_for("document.querySelector('#table2 td') && /8250/.test(document.querySelector('#table2').innerText)", 60)
check(ok, paste0("PATC: pasted demo sequence calculated: ", gsub("\\s+", " ", ev("document.querySelector('#table2') ? document.querySelector('#table2').innerText.slice(0,160) : ''"))))
check(!isTRUE(ev("!!document.querySelector('#shiny-disconnected-overlay')")), "PATC: not disconnected"); shot("patc")

# piRNAi: gene search and a simple design
check(open("/piRNAi/"), "piRNAi: page loads and the Shiny connection is up")
invisible(ev("Shiny.setInputValue('geneinput', 'him-5'); $('#actiongenesearch').click(); true")); Sys.sleep(4)
invisible(ev("$('#actionPI').click(); true")); ok <- wait_for("document.body.innerText.indexOf('D1086.4a') > -1 && !!document.querySelector('#SelPiTab table')", 60)
check(ok, "piRNAi: gene him-5 found and the designed sg-piRNA table is shown")
check(!isTRUE(ev("!!document.querySelector('#shiny-disconnected-overlay')")), "piRNAi: not disconnected"); shot("pirnai")

# transgene builder: loads over the websocket under the /transgenebuilder/ prefix
check(open("/transgenebuilder/"), "Transgene builder: page loads and the Shiny connection is up")
Sys.sleep(5)
check(grepl("Transgene Parameters", ev("document.body.innerText")) && grepl("Sequence Adaptation", ev("document.body.innerText")), "Transgene builder: the interface is drawn (Transgene Parameters, Sequence Adaptation)")
check(!isTRUE(ev("!!document.querySelector('#shiny-disconnected-overlay')")), "Transgene builder: not disconnected"); shot("transgenebuilder")
check(length(errors) == 0, paste0("no JavaScript errors (", length(errors), ")"))
cat(if (fails == 0) "\nAPPS CHECK PASSED\n" else paste0("\nAPPS CHECK FAILED (", fails, ")\n"))
