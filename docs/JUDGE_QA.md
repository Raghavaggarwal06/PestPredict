# Judge questions and evidence-based answers

**Does “PestPredict” forecast future weeds?** No. The current model classifies pixels in an image already captured, identifying potential crop, weed and background regions. “Prediction” is the ML term for that classification. Future weed-emergence forecasting is not implemented or validated.

**How is this different from PIX4Dfields?** In the inspected Magic Tool workflow, users mark Select/Ignore cells and review the result. Our trained baseline predicts without per-field examples. Other vendors already advertise automated weed analytics, so automation alone is not unique. We are testing a local, transparent ML/GIS review workflow; we have not run a fair accuracy comparison.

**Why would an operator pay?** Potential value is reduced preparation/review time and better documentation of candidate areas. That is a hypothesis. Customer interviews, task timing, reliability and economics still need validation; no revenue, customer success or savings are asserted.

**How accurate is it?** On all 26 spatially held-out WeedsGalore scenes: precision 76.33%, recall 87.58%, F1 81.57%, IoU 68.87%. These are from one German maize field and are not a guarantee for a new farm.

**Does it work in Indiana?** We can run the software on separately supplied imagery, but lack reviewed labels and confirmed public-display permission. No Indiana accuracy is established. Multiple independent fields are required for an honest validation.

**Does knowing the crop is corn solve the private-data problem?** The provider's maize confirmation helps select an appropriate annotation task. Row patterns can guide expert review, but they do not verify every plant or pixel. We still need blinded labels, permission and independent-field evaluation; no automatic row-based truth or performance improvement is claimed.

**What happens when weeds are missed?** The operator must review results and ground observations. The complete test includes 61,763 missed weed pixels; pixel count is not a count of missed plants. Uncertainty, small weeds and crop confusion remain limitations. The prototype cannot initiate spraying.

**Does it reduce herbicide use?** Not demonstrated. Predicted coverage is not confirmed infestation, and candidate area is not chemical-use reduction. Dose, efficacy, implement constraints and supervised trials are outside this prototype.

**Can DJI Agras or Hylio import this GeoJSON?** Not validated. Some vendor workflows accept GeoJSON or other GIS formats with specific mission semantics. Our candidate polygons lack verified aircraft-specific schema/mission validation. A shared extension does not establish compatibility.

**What is it trained on?** WeedsGalore public maize imagery, 104 training scenes; 26 validation scenes select the checkpoint. Weed species were merged, with crop/background retained. The trained RGB baseline is small and reproducible; data attribution/license are provided.

**Does multispectral improve it?** The authors' research motivates additional bands, but this project's reported model is RGB. We have not measured a multispectral improvement. Band registration, calibration, label compatibility and a fair independently held-out comparison are needed.

**Are the displayed GIS regions actual weeds?** In the public synthetic-reference exercise they are invented test geometry, explicitly labeled. Real scene overlays are model predictions with legitimate reference masks available for comparison. Neither is an approved spraying instruction.

**What is the commercialization path?** Permission and licensing decisions; labeled independent-field validation; agronomist/operator usability studies; positional/boundary validation; verified machine interfaces and supervised trials. Pricing, savings, generalization and market demand remain open questions.
