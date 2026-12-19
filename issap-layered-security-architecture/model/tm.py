#!/usr/bin/env python3
import sys
from pytm import TM, Actor, Boundary, Server, Datastore, Dataflow

HARDENED = "--hardened" in sys.argv
if HARDENED:
    sys.argv.remove("--hardened")

tm = TM("Northwind Records Platform")
tm.description = "Three-zone records platform with WAF, IdP, issuing CA and DB."
tm.isordered = True
tm.mergeResponses = True

internet = Boundary("Internet")
edge = Boundary("Edge zone 172.30.10.0/24")
app_zone = Boundary("App zone 172.30.20.0/24")
data_zone = Boundary("Data zone 172.30.30.0/24")

clinician = Actor("Clinician")
clinician.inBoundary = internet

waf = Server("WAF reverse proxy")
waf.inBoundary = edge
waf.OS = "Linux"

api = Server("Records API")
api.inBoundary = app_zone
api.OS = "Linux"

idp = Server("Keycloak IdP")
idp.inBoundary = app_zone

ca = Server("step-ca issuing CA")
ca.inBoundary = app_zone

db = Datastore("Patient DB")
db.inBoundary = data_zone
db.isSQL = True

f_login = Dataflow(clinician, idp, "OIDC token request")
f_login.protocol = "HTTPS"
f_login.dstPort = 8080

f_req = Dataflow(clinician, waf, "Records request")
f_req.protocol = "HTTPS"
f_req.dstPort = 8443

f_proxy = Dataflow(waf, api, "Proxied request")
f_proxy.protocol = "HTTP"
f_proxy.dstPort = 8000

f_jwks = Dataflow(api, idp, "JWKS key fetch")
f_jwks.protocol = "HTTP"
f_jwks.dstPort = 8080

f_sql = Dataflow(api, db, "SQL query")
f_sql.protocol = "PostgreSQL"
f_sql.dstPort = 5432

f_enrol = Dataflow(waf, ca, "Certificate enrolment")
f_enrol.protocol = "HTTPS"
f_enrol.dstPort = 9000

if HARDENED:
    waf.controls.sanitizesInput = True
    waf.controls.validatesInput = True
    waf.controls.isHardened = True

    api.controls.authorizesSource = True
    api.controls.hasAccessControl = True
    api.controls.validatesInput = True
    api.controls.encodesOutput = True

    db.controls.isHardened = True

    f_login.controls.isEncrypted = True
    f_req.controls.isEncrypted = True

if "--findings" in sys.argv:
    tm.check()
    tm.resolve()
    for f in tm.findings:
        print(f"{f.threat_id}\t{f.severity}\t{f.target}")
    print(f"TOTAL\t{len(tm.findings)}")
else:
    tm.process()
