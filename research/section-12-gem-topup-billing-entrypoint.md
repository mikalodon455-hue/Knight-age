# Section 12 — “Buy more gems” UI entrypoint and Billing bridge audit

Status: end-to-end static audit of the visible “Buy more gems” row and its possible connection to the in-app billing manager. This document complements the existing billing notes in sections 420–429 of server-selection-control-plane.md and resolves the open UI-callback question in section 429. It does not re-document the billing library internals or the server-side consume notification.

Source APK: Chú Bé Rồng Online 2.5.0, package com.bluedragonss.boysss, versionCode 292, SHA-256 10b01c8476e4345f6b01d8422c35244c2b2d7bbac7e5714fae636a75f9437448. No runtime execution, Play purchase, live server traffic or APK modification was performed.

## 1. Scope and boundaries

This section follows:
- the localized “Buy more gems” string to its renderer branch;
- the screen state required to display that row;
- all Smali writers of the screen-state field;
- the touch/update branch that would process a selection;
- all direct call sites of InapV3.Purchase(String);
- the Activity lifecycle wiring that initializes Billing and handles results/consumption.

It does not repeat:
- InapV3 / AndroidInappBilling implementation details already documented in sections 420 and 423;
- server purchase-consumption notification opcode 0x72 already documented in section 425;
- generic b0/y menu/render/input framework;
- unrelated shop, market, consignment or item-purchase systems.

## 2. The visible label is a renderer-only branch

The English localization resolves Z/Y.j to “Buy more gems”. The only non-localization use of that field found in the original Smali is in b0/y.T(La0/b;)V.

That renderer reads b0/y.D and has a dedicated D == 26 branch that draws Z/Y.j. The branch draws text using the normal menu text renderer. It does not:
- instantiate InapV3;
- call InapV3.Purchase(String);
- call AndroidInappBilling.purchase(...);
- construct a product/SKU identifier;
- open a browser, URL or external Activity;
- create a billing request or attach a purchase callback.

The label is therefore not itself evidence of a working purchase action.

## 3. State 26 has no discovered setter

A whole-tree search of the decoded Smali found writes to b0/y.D only in b0/y.smali, b0/l.smali and Z/c.smali. No direct write of the value 26 was found.

The b0/y state initializers assign fixed states including 0–25 (with some values skipped); none assigns 26. The external writers are:
- b0/l.x(Z): writes a dynamic register to D, but that register is assigned only 14 or 10 in this method;
- another b0/l path: writes D=3;
- Z/c: writes D=10.

The remaining b0/y writers assign their own explicit screen states, including 22 and 24 in the update path, but not 26. The a0/a references to b0/y.D are reads, not writes.

Therefore, within the decoded Java/Smali call graph, no reachable screen transition to D=26 was identified. The “Buy more gems” renderer branch appears orphaned/unreachable in this APK version. This is a static reachability conclusion; it does not exclude mutation through an unobserved native/reflection path, for which no evidence was found.

## 4. What would happen if state 26 were forced

The generic b0/y.q1() input dispatcher includes a state-26 switch entry and routes it to b0/y.t1(), the shared row/touch selection handler.

The frame/update method b0/y.o1() is called by f0/a.a(). It has a D=26 branch. When a selection is pending and x0 is not the -1 sentinel, the branch reaches:
- read of MainActivity.b;
- throw v13.

In this method, v13 was initialized to zero and is not reassigned before this branch. The instruction therefore executes throw null (a NullPointerException) if the D=26 selection branch is reached with a selected row. No purchase call follows it.

This is not proof of an observed device crash; no runtime test was performed. It is the literal static behavior of the branch if entered.

## 5. Billing manager exists, but purchase initiation has no caller

The class com.android.vending.billing.InapV3 implements a public Purchase(String) method. That method checks readyToPurchase, stores the supplied product ID and delegates into its billing helper when the required service/product conditions are met.

A whole-tree search of the original decoded Smali found:
- the method definition InapV3.Purchase(String);
- zero invoke call sites to InapV3.Purchase(String);
- no direct call site from b0/y or the “Buy more gems” branch;
- no other UI method that bridges this label to a product ID or purchase request.

The manager's purchase method is implemented but is not statically connected to the game UI in this APK. The row does not select a SKU or invoke it.

## 6. What the Activity actually wires into Billing

The Activity does integrate the Billing manager for lifecycle/result/reconciliation work:

| Activity path | Billing call | Client-side role established |
|---|---|---|
| MainActivity.onCreate path | InapV3.instance().init(activity) | initialize/bind the in-app billing manager |
| MainActivity.a() helper | handleAllPurchases() | process/restored purchase records |
| MainActivity purchase-result path | Result(requestCode,resultCode,intent) | forward Activity result to Billing |
| MainActivity.onDestroy() | Canel() | stop/cancel Billing service integration |
| server-directed purchase-consume path | consumePurchase(token) | consume a supplied purchase token |

The existing section 425 describes the server-directed consume message. That path is a consume/reconciliation path, not a UI purchase-initiation call.

InapV3.onBillingInitialized() sets readyToPurchase=true. The callback and purchase verification/reconciliation behavior remain as documented in the existing billing sections; this report only establishes that the game UI does not call the public Purchase method.

## 7. Negative search and conclusion

The following searches were performed across the original decoded Smali tree:
- all references to Z/Y.j (“Buy more gems”);
- all writes to b0/y.D;
- all invocations of InapV3.Purchase(String);
- all direct Billing manager references in MainActivity;
- all direct AndroidInappBilling purchase call paths.

The evidence supports this conclusion:

**The APK contains an in-app billing manager and a “Buy more gems” text branch, but no reachable UI-to-purchase route was identified.** The text branch is attached to state D=26, for which no setter was found; its update branch throws null if forced into a selected-row path; and InapV3.Purchase(String) has no direct call sites.

Do not claim that this client can currently initiate a gem purchase from that label. Also do not claim that Billing is entirely absent: initialization, Activity-result forwarding, purchase restoration and server-directed consumption code are present.

## 8. Source paths and evidence scope

- smali/b0/y.smali: D=26 label renderer, q1 state-26 touch dispatch, o1 update branch and all b0/y.D writes.
- smali/b0/l.smali: external dynamic state writers; the relevant x(Z) path writes only the values 10 or 14.
- smali/Z/c.smali: external D=10 writer.
- smali/com/android/vending/billing/InapV3.smali: Purchase(String), init(Activity), billing callbacks and purchase manager.
- smali/com/android/vending/billing/AndroidInappBilling.smali and smali/o/*.smali: billing helper/service integration, referenced but not re-documented.
- smali/com/blue/dragonball/MainActivity.smali: Billing init, result forwarding, consume and teardown call sites.
- smali/Z/S.smali and smali/Z/Y.smali: localization definition for “Buy more gems”.

This report is static source analysis only. It does not test Play Store availability, account eligibility, product catalogue responses, real purchase UI, server validation or actual payment.
