# ZAP Scanning Report

ZAP by [Checkmarx](https://checkmarx.com/).


## Summary of Alerts

| Risk Level | Number of Alerts |
| --- | --- |
| High | 0 |
| Medium | 0 |
| Low | 3 |
| Informational | 3 |




## Insights

| Level | Reason | Site | Description | Statistic |
| --- | --- | --- | --- | --- |
| Medium | Exceeded High | http://app:8000 | Percentage of responses with status code 4xx | 94 % |
| Info | Informational | http://app:8000 | Percentage of responses with status code 2xx | 4 % |
| Info | Informational | http://app:8000 | Percentage of endpoints with content type application/json | 98 % |
| Info | Informational | http://app:8000 | Percentage of endpoints with content type text/html | 1 % |
| Info | Informational | http://app:8000 | Percentage of endpoints with method DELETE | 18 % |
| Info | Informational | http://app:8000 | Percentage of endpoints with method GET | 48 % |
| Info | Informational | http://app:8000 | Percentage of endpoints with method PATCH | 1 % |
| Info | Informational | http://app:8000 | Percentage of endpoints with method POST | 25 % |
| Info | Informational | http://app:8000 | Percentage of endpoints with method PUT | 5 % |
| Info | Informational | http://app:8000 | Count of total endpoints | 86    |
| Info | Informational | http://app:8000 | Percentage of slow responses | 1 % |







## Alerts

| Name | Risk Level | Number of Instances |
| --- | --- | --- |
| A Server Error response code was returned by the server | Low | 4 |
| Timestamp Disclosure - Unix | Low | 1 |
| Unexpected Content-Type was returned | Low | 2 |
| A Client Error response code was returned by the server | Informational | 75 |
| Authentication Request Identified | Informational | 2 |
| Session Management Response Identified | Informational | 12 |




## Alert Detail



### [ A Server Error response code was returned by the server ](https://www.zaproxy.org/docs/alerts/100000/)



##### Low (High)

### Description

A response code of 500 was returned by the server.
This may indicate that the application is failing to handle unexpected input correctly.
Raised by the 'Alert on HTTP Response Code Error' script

* URL: http://app:8000/api/auteurs/2578570347654912503
  * Node Name: `http://app:8000/api/auteurs/2578570347654912503`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `500`
  * Other Info: ``
* URL: http://app:8000/api/livres/168030073851222021
  * Node Name: `http://app:8000/api/livres/168030073851222021`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `500`
  * Other Info: ``
* URL: http://app:8000/api/prets/2672055614325444136
  * Node Name: `http://app:8000/api/prets/2672055614325444136`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `500`
  * Other Info: ``
* URL: http://app:8000/api/utilisateurs/488617444858866362
  * Node Name: `http://app:8000/api/utilisateurs/488617444858866362`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `500`
  * Other Info: ``


Instances: 4

### Solution



### Reference



#### CWE Id: [ 388 ](https://cwe.mitre.org/data/definitions/388.html)


#### WASC Id: 20

#### Source ID: 4

### [ Timestamp Disclosure - Unix ](https://www.zaproxy.org/docs/alerts/10096/)



##### Low (Low)

### Description

A timestamp was disclosed by the application/web server. - Unix

* URL: http://app:8000/api/auteurs
  * Node Name: `http://app:8000/api/auteurs`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `1795728512`
  * Other Info: `1795728512, which evaluates to: 2026-11-26 21:28:32.`


Instances: 1

### Solution

Manually confirm that the timestamp data is not sensitive, and that the data cannot be aggregated to disclose exploitable patterns.

### Reference


* [ https://cwe.mitre.org/data/definitions/200.html ](https://cwe.mitre.org/data/definitions/200.html)


#### CWE Id: [ 497 ](https://cwe.mitre.org/data/definitions/497.html)


#### WASC Id: 13

#### Source ID: 3

### [ Unexpected Content-Type was returned ](https://www.zaproxy.org/docs/alerts/100001/)



##### Low (High)

### Description

A Content-Type of text/html was returned by the server.
This is not one of the types expected to be returned by an API.
Raised by the 'Alert on Unexpected Content Types' script

* URL: http://app:8000
  * Node Name: `http://app:8000`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``
* URL: http://app:8000/
  * Node Name: `http://app:8000/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `text/html`
  * Other Info: ``


Instances: 2

### Solution



### Reference




#### Source ID: 4

### [ A Client Error response code was returned by the server ](https://www.zaproxy.org/docs/alerts/100000/)



##### Informational (High)

### Description

A response code of 401 was returned by the server.
This may indicate that the application is failing to handle unexpected input correctly.
Raised by the 'Alert on HTTP Response Code Error' script

* URL: http://app:8000/api/auteurs/10
  * Node Name: `http://app:8000/api/auteurs/10`
  * Method: `DELETE`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://app:8000/api/auteurs/10/
  * Node Name: `http://app:8000/api/auteurs/10/`
  * Method: `DELETE`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://app:8000/api/exemplaires/10
  * Node Name: `http://app:8000/api/exemplaires/10`
  * Method: `DELETE`
  * Parameter: ``
  * Attack: ``
  * Evidence: `409`
  * Other Info: ``
* URL: http://app:8000/api/exemplaires/10/
  * Node Name: `http://app:8000/api/exemplaires/10/`
  * Method: `DELETE`
  * Parameter: ``
  * Attack: ``
  * Evidence: `409`
  * Other Info: ``
* URL: http://app:8000/api/livres/10
  * Node Name: `http://app:8000/api/livres/10`
  * Method: `DELETE`
  * Parameter: ``
  * Attack: ``
  * Evidence: `409`
  * Other Info: ``
* URL: http://app:8000/api/livres/10/
  * Node Name: `http://app:8000/api/livres/10/`
  * Method: `DELETE`
  * Parameter: ``
  * Attack: ``
  * Evidence: `409`
  * Other Info: ``
* URL: http://app:8000/api/reservations/10
  * Node Name: `http://app:8000/api/reservations/10`
  * Method: `DELETE`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://app:8000/api/reservations/10/
  * Node Name: `http://app:8000/api/reservations/10/`
  * Method: `DELETE`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://app:8000/computeMetadata/v1/
  * Node Name: `http://app:8000/computeMetadata/v1/`
  * Method: `DELETE`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://app:8000/latest/meta-data/
  * Node Name: `http://app:8000/latest/meta-data/`
  * Method: `DELETE`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://app:8000/metadata/instance
  * Node Name: `http://app:8000/metadata/instance`
  * Method: `DELETE`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://app:8000/metadata/v1
  * Node Name: `http://app:8000/metadata/v1`
  * Method: `DELETE`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://app:8000/opc/v1/instance/
  * Node Name: `http://app:8000/opc/v1/instance/`
  * Method: `DELETE`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://app:8000/opc/v2/instance/
  * Node Name: `http://app:8000/opc/v2/instance/`
  * Method: `DELETE`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://app:8000/openstack/latest/meta_data.json
  * Node Name: `http://app:8000/openstack/latest/meta_data.json`
  * Method: `DELETE`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://app:8000/284182886150228539
  * Node Name: `http://app:8000/284182886150228539`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://app:8000/api
  * Node Name: `http://app:8000/api`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://app:8000/api/
  * Node Name: `http://app:8000/api/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://app:8000/api/5226565422944804013
  * Node Name: `http://app:8000/api/5226565422944804013`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://app:8000/api/audit%3Faction=&utilisateur_id=&page=1&taille=50
  * Node Name: `http://app:8000/api/audit (action,page,taille,utilisateur_id)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `422`
  * Other Info: ``
* URL: http://app:8000/api/auteurs/10
  * Node Name: `http://app:8000/api/auteurs/10`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://app:8000/api/auteurs/10/
  * Node Name: `http://app:8000/api/auteurs/10/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://app:8000/api/auteurs/actuator/health
  * Node Name: `http://app:8000/api/auteurs/actuator/health`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://app:8000/api/auth
  * Node Name: `http://app:8000/api/auth`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://app:8000/api/auth/
  * Node Name: `http://app:8000/api/auth/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://app:8000/api/auth/967164552896248287
  * Node Name: `http://app:8000/api/auth/967164552896248287`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://app:8000/api/dashboard%3Fdebut=&fin=&categorie=
  * Node Name: `http://app:8000/api/dashboard (categorie,debut,fin)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `422`
  * Other Info: ``
* URL: http://app:8000/api/exemplaires
  * Node Name: `http://app:8000/api/exemplaires`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://app:8000/api/exemplaires/
  * Node Name: `http://app:8000/api/exemplaires/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://app:8000/api/exemplaires/2658247968068260430
  * Node Name: `http://app:8000/api/exemplaires/2658247968068260430`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `405`
  * Other Info: ``
* URL: http://app:8000/api/livres%3Fq=&categorie=&auteur=&disponible=&page=1&taille=20
  * Node Name: `http://app:8000/api/livres (auteur,categorie,disponible,page,q,taille)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `422`
  * Other Info: ``
* URL: http://app:8000/api/livres/10/7702729745533992069
  * Node Name: `http://app:8000/api/livres/10/7702729745533992069`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://app:8000/api/penalites
  * Node Name: `http://app:8000/api/penalites`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://app:8000/api/penalites/
  * Node Name: `http://app:8000/api/penalites/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://app:8000/api/penalites/10
  * Node Name: `http://app:8000/api/penalites/10`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://app:8000/api/penalites/10/
  * Node Name: `http://app:8000/api/penalites/10/`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://app:8000/api/penalites/10/8339644776288957437
  * Node Name: `http://app:8000/api/penalites/10/8339644776288957437`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://app:8000/api/penalites/1797339763856251922
  * Node Name: `http://app:8000/api/penalites/1797339763856251922`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://app:8000/api/prets%3Fstatut=
  * Node Name: `http://app:8000/api/prets (statut)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `422`
  * Other Info: ``
* URL: http://app:8000/api/prets/10/4088541021727405286
  * Node Name: `http://app:8000/api/prets/10/4088541021727405286`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://app:8000/api/reservations/3109446850870916039
  * Node Name: `http://app:8000/api/reservations/3109446850870916039`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `405`
  * Other Info: ``
* URL: http://app:8000/api/utilisateurs%3Frole=
  * Node Name: `http://app:8000/api/utilisateurs (role)`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `422`
  * Other Info: ``
* URL: http://app:8000/api/utilisateurs/10/2196318844948514436
  * Node Name: `http://app:8000/api/utilisateurs/10/2196318844948514436`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://app:8000/api/utilisateurs/10/role
  * Node Name: `http://app:8000/api/utilisateurs/10/role ()({role})`
  * Method: `PATCH`
  * Parameter: ``
  * Attack: ``
  * Evidence: `422`
  * Other Info: ``
* URL: http://app:8000/api/auteurs
  * Node Name: `http://app:8000/api/auteurs ()({nom})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `422`
  * Other Info: ``
* URL: http://app:8000/api/auth/login
  * Node Name: `http://app:8000/api/auth/login ()({email,mot_de_passe})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `401`
  * Other Info: ``
* URL: http://app:8000/api/auth/login
  * Node Name: `http://app:8000/api/auth/login ()({email,mot_de_passe})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `422`
  * Other Info: ``
* URL: http://app:8000/api/auth/login
  * Node Name: `http://app:8000/api/auth/login ()({email,mot_de_passe})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `429`
  * Other Info: ``
* URL: http://app:8000/api/auth/login/
  * Node Name: `http://app:8000/api/auth/login/ ()({email,mot_de_passe})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `429`
  * Other Info: ``
* URL: http://app:8000/api/livres
  * Node Name: `http://app:8000/api/livres ()({isbn,titre,categorie,annee,auteur_ids:[]})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `422`
  * Other Info: ``
* URL: http://app:8000/api/livres
  * Node Name: `http://app:8000/api/livres ()({isbn,titre,categorie,annee,auteur_ids:[{}]})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `422`
  * Other Info: ``
* URL: http://app:8000/api/livres/
  * Node Name: `http://app:8000/api/livres/ ()({isbn,titre,categorie,annee,auteur_ids:[{}]})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `422`
  * Other Info: ``
* URL: http://app:8000/api/livres/10/exemplaires
  * Node Name: `http://app:8000/api/livres/10/exemplaires ()({code})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `409`
  * Other Info: ``
* URL: http://app:8000/api/livres/10/exemplaires
  * Node Name: `http://app:8000/api/livres/10/exemplaires ()({code})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `422`
  * Other Info: ``
* URL: http://app:8000/api/livres/10/exemplaires/
  * Node Name: `http://app:8000/api/livres/10/exemplaires/ ()({code})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `422`
  * Other Info: ``
* URL: http://app:8000/api/penalites/10/payer
  * Node Name: `http://app:8000/api/penalites/10/payer`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://app:8000/api/penalites/10/payer/
  * Node Name: `http://app:8000/api/penalites/10/payer/`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://app:8000/api/prets
  * Node Name: `http://app:8000/api/prets ()({adherent_id,exemplaire_id})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://app:8000/api/prets
  * Node Name: `http://app:8000/api/prets ()({adherent_id,exemplaire_id})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `422`
  * Other Info: ``
* URL: http://app:8000/api/prets/
  * Node Name: `http://app:8000/api/prets/ ()({adherent_id,exemplaire_id})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://app:8000/api/prets/10/cloture
  * Node Name: `http://app:8000/api/prets/10/cloture`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `409`
  * Other Info: ``
* URL: http://app:8000/api/prets/10/cloture/
  * Node Name: `http://app:8000/api/prets/10/cloture/`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `409`
  * Other Info: ``
* URL: http://app:8000/api/prets/10/retour
  * Node Name: `http://app:8000/api/prets/10/retour`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `409`
  * Other Info: ``
* URL: http://app:8000/api/prets/10/retour/
  * Node Name: `http://app:8000/api/prets/10/retour/`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `409`
  * Other Info: ``
* URL: http://app:8000/api/reservations
  * Node Name: `http://app:8000/api/reservations ()({livre_id})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `403`
  * Other Info: ``
* URL: http://app:8000/api/reservations/
  * Node Name: `http://app:8000/api/reservations/ ()({livre_id})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `403`
  * Other Info: ``
* URL: http://app:8000/api/utilisateurs
  * Node Name: `http://app:8000/api/utilisateurs ()({email,nom,mot_de_passe,role})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `409`
  * Other Info: ``
* URL: http://app:8000/api/utilisateurs
  * Node Name: `http://app:8000/api/utilisateurs ()({email,nom,mot_de_passe,role})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `422`
  * Other Info: ``
* URL: http://app:8000/api/utilisateurs/
  * Node Name: `http://app:8000/api/utilisateurs/ ()({email,nom,mot_de_passe,role})`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `409`
  * Other Info: ``
* URL: http://app:8000/api/auteurs/10
  * Node Name: `http://app:8000/api/auteurs/10 ()({nom})`
  * Method: `PUT`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://app:8000/api/auteurs/10
  * Node Name: `http://app:8000/api/auteurs/10 ()({nom})`
  * Method: `PUT`
  * Parameter: ``
  * Attack: ``
  * Evidence: `422`
  * Other Info: ``
* URL: http://app:8000/api/auteurs/10/
  * Node Name: `http://app:8000/api/auteurs/10/ ()({nom})`
  * Method: `PUT`
  * Parameter: ``
  * Attack: ``
  * Evidence: `404`
  * Other Info: ``
* URL: http://app:8000/api/livres/10
  * Node Name: `http://app:8000/api/livres/10 ()({isbn,titre,categorie,annee,auteur_ids:[]})`
  * Method: `PUT`
  * Parameter: ``
  * Attack: ``
  * Evidence: `422`
  * Other Info: ``
* URL: http://app:8000/api/livres/10
  * Node Name: `http://app:8000/api/livres/10 ()({isbn,titre,categorie,annee,auteur_ids:[{}]})`
  * Method: `PUT`
  * Parameter: ``
  * Attack: ``
  * Evidence: `422`
  * Other Info: ``
* URL: http://app:8000/api/livres/10/
  * Node Name: `http://app:8000/api/livres/10/ ()({isbn,titre,categorie,annee,auteur_ids:[{}]})`
  * Method: `PUT`
  * Parameter: ``
  * Attack: ``
  * Evidence: `422`
  * Other Info: ``


Instances: 75

### Solution



### Reference



#### CWE Id: [ 388 ](https://cwe.mitre.org/data/definitions/388.html)


#### WASC Id: 20

#### Source ID: 4

### [ Authentication Request Identified ](https://www.zaproxy.org/docs/alerts/10111/)



##### Informational (High)

### Description

The given request has been identified as an authentication request. The 'Other Info' field contains a set of key=value lines which identify any relevant fields. If the request is in a context which has an Authentication Method set to "Auto-Detect" then this rule will change the authentication to match the request identified.

* URL: http://app:8000/api/utilisateurs
  * Node Name: `http://app:8000/api/utilisateurs ()({email,nom,mot_de_passe,role})`
  * Method: `POST`
  * Parameter: `email`
  * Attack: ``
  * Evidence: `mot_de_passe`
  * Other Info: `userParam=email
userValue=zaproxy@example.com
passwordParam=mot_de_passe`
* URL: http://app:8000/api/auth/login
  * Node Name: `http://app:8000/api/auth/login ()({email,mot_de_passe})`
  * Method: `POST`
  * Parameter: `email`
  * Attack: ``
  * Evidence: `mot_de_passe`
  * Other Info: `userParam=email
userValue=zaproxy@example.com
passwordParam=mot_de_passe`


Instances: 2

### Solution

This is an informational alert rather than a vulnerability and so there is nothing to fix.

### Reference


* [ https://www.zaproxy.org/docs/desktop/addons/authentication-helper/auth-req-id/ ](https://www.zaproxy.org/docs/desktop/addons/authentication-helper/auth-req-id/)



#### Source ID: 3

### [ Session Management Response Identified ](https://www.zaproxy.org/docs/alerts/10112/)



##### Informational (Medium)

### Description

The given response has been identified as containing a session management token. The 'Other Info' field contains a set of header tokens that can be used in the Header Based Session Management Method. If the request is in a context which has a Session Management Method set to "Auto-Detect" then this rule will change the session management to use the tokens identified.

* URL: http://app:8000/api/utilisateurs/10
  * Node Name: `http://app:8000/api/utilisateurs/10`
  * Method: `DELETE`
  * Parameter: `csrf_token`
  * Attack: ``
  * Evidence: `csrf_token`
  * Other Info: `cookie:csrf_token`
* URL: http://app:8000/api/auteurs/10
  * Node Name: `http://app:8000/api/auteurs/10`
  * Method: `GET`
  * Parameter: `csrf_token`
  * Attack: ``
  * Evidence: `csrf_token`
  * Other Info: `cookie:csrf_token`
* URL: http://app:8000/api/auth/me
  * Node Name: `http://app:8000/api/auth/me`
  * Method: `GET`
  * Parameter: `csrf_token`
  * Attack: ``
  * Evidence: `csrf_token`
  * Other Info: `cookie:csrf_token`
* URL: http://app:8000/api/utilisateurs%3Frole=
  * Node Name: `http://app:8000/api/utilisateurs (role)`
  * Method: `GET`
  * Parameter: `csrf_token`
  * Attack: ``
  * Evidence: `csrf_token`
  * Other Info: `cookie:csrf_token`
* URL: http://app:8000/api/utilisateurs/10
  * Node Name: `http://app:8000/api/utilisateurs/10`
  * Method: `GET`
  * Parameter: `csrf_token`
  * Attack: ``
  * Evidence: `csrf_token`
  * Other Info: `cookie:csrf_token`
* URL: http://app:8000/openapi.json
  * Node Name: `http://app:8000/openapi.json`
  * Method: `GET`
  * Parameter: `csrf_token`
  * Attack: ``
  * Evidence: `csrf_token`
  * Other Info: `cookie:csrf_token`
* URL: http://app:8000/api/utilisateurs/10/role
  * Node Name: `http://app:8000/api/utilisateurs/10/role ()({role})`
  * Method: `PATCH`
  * Parameter: `csrf_token`
  * Attack: ``
  * Evidence: `csrf_token`
  * Other Info: `cookie:csrf_token`
* URL: http://app:8000/api/auteurs
  * Node Name: `http://app:8000/api/auteurs ()({nom})`
  * Method: `POST`
  * Parameter: `csrf_token`
  * Attack: ``
  * Evidence: `csrf_token`
  * Other Info: `cookie:csrf_token`
* URL: http://app:8000/api/auth/login
  * Node Name: `http://app:8000/api/auth/login ()({email,mot_de_passe})`
  * Method: `POST`
  * Parameter: `csrf_token`
  * Attack: ``
  * Evidence: `csrf_token`
  * Other Info: `cookie:csrf_token`
* URL: http://app:8000/api/auth/logout
  * Node Name: `http://app:8000/api/auth/logout`
  * Method: `POST`
  * Parameter: `csrf_token`
  * Attack: ``
  * Evidence: `csrf_token`
  * Other Info: `cookie:csrf_token`
* URL: http://app:8000/api/utilisateurs
  * Node Name: `http://app:8000/api/utilisateurs ()({email,nom,mot_de_passe,role})`
  * Method: `POST`
  * Parameter: `csrf_token`
  * Attack: ``
  * Evidence: `csrf_token`
  * Other Info: `cookie:csrf_token`
* URL: http://app:8000/api/livres/10
  * Node Name: `http://app:8000/api/livres/10 ()({isbn,titre,categorie,annee,auteur_ids:[{}]})`
  * Method: `PUT`
  * Parameter: `csrf_token`
  * Attack: ``
  * Evidence: `csrf_token`
  * Other Info: `cookie:csrf_token`


Instances: 12

### Solution

This is an informational alert rather than a vulnerability and so there is nothing to fix.

### Reference


* [ https://www.zaproxy.org/docs/desktop/addons/authentication-helper/session-mgmt-id/ ](https://www.zaproxy.org/docs/desktop/addons/authentication-helper/session-mgmt-id/)



#### Source ID: 3


