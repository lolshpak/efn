# Project brief

## User and situation
Who needs the system? What happens now, and what should become better?

Shelf staff in a small grocery store check expiry dates by hand, one product at a time. This is slow, so checks are done rarely and some items are missed. Expired products can stay on the shelf, and products close to expiry are found too late to discount.
## What the system should do
- Input: Photo of a packaged product
- Useful output: Sell soon, remove now, check by hand
- Action or decision after the output: the staff member leaves the product, marks it for discount, or removes it from the shelf

## Why AI may help
What pattern may need to be learned? What rules, interface, people, or review steps also belong to the system?

The pattern to learn is finding and reading the date on the package. Dates are printed in many fonts and formats, as dot-matrix or embossed text, on curved or shiny surfaces. Fixed rules cannot cover this variety.
Parts of the system that are not the model:

- the rule that compares the date with today and with the store's removal period (fixed rules, no learning);
- the phone interface for taking the photo and showing the status;
- a log of each check: photo, date read, status, time;
- the staff member, who confirms before removing a product;
- the "check by hand" path when the date is unreadable.

## Initial data plan
- Where the data may come from: own photos of packaged products. A public expiry-date image set may also exist.
- What we can access now: packaged products at stores 
- What still needs confirmation: what removal rule a real store uses, whether a ready-made text reader can read dot-matrix and embossed dates at all, whether the public image set is available

## Three next actions
1.team member photographs about 30 packaged products with the date visible and records the true date in a shared table
2.Find out how stores check dates now, when they remove products
3.Try a ready-made text reader on 10 of our photos to see whether the dates are readable, and check the public image set's availability and licence.