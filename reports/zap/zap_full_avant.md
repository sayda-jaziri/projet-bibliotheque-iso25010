# ZAP Scanning Report

ZAP by [Checkmarx](https://checkmarx.com/).


## Summary of Alerts

| Risk Level | Number of Alerts |
| --- | --- |
| High | 1 |
| Medium | 0 |
| Low | 2 |
| Informational | 3 |




## Insights

| Level | Reason | Site | Description | Statistic |
| --- | --- | --- | --- | --- |
| Medium | Exceeded High | http://app:8000 | Percentage of responses with status code 4xx | 50 % |
| Low | Exceeded High | http://app:8000 | Percentage of slow responses | 61 % |
| Info | Informational | http://app:8000 | Percentage of responses with status code 2xx | 51 % |
| Info | Informational | http://app:8000 | Percentage of responses with status code 3xx | 4 % |
| Info | Informational | http://app:8000 | Percentage of responses with status code 5xx | 1 % |
| Info | Informational | http://app:8000 | Percentage of endpoints with content type text/html | 64 % |
| Info | Informational | http://app:8000 | Percentage of endpoints with method GET | 37 % |
| Info | Informational | http://app:8000 | Percentage of endpoints with method POST | 62 % |
| Info | Informational | http://app:8000 | Count of total endpoints | 833    |







## Alerts

| Name | Risk Level | Number of Instances |
| --- | --- | --- |
| Path Traversal | High | 4 |
| Application Error Disclosure | Low | 1 |
| Timestamp Disclosure - Unix | Low | Systemic |
| Authentication Request Identified | Informational | 1 |
| Session Management Response Identified | Informational | 4 |
| User Controllable HTML Element Attribute (Potential XSS) | Informational | 2 |




## Alert Detail



### [ Path Traversal ](https://www.zaproxy.org/docs/alerts/6/)



##### High (Low)

### Description

The Path Traversal attack technique allows an attacker access to files, directories, and commands that potentially reside outside the web document root directory. An attacker may manipulate a URL in such a way that the web site will execute or reveal the contents of arbitrary files anywhere on the web server. Any device that exposes an HTTP-based interface is potentially vulnerable to Path Traversal.

Most web sites restrict user access to a specific portion of the file-system, typically called the "web document root" or "CGI root" directory. These directories contain the files intended for user access and the executable necessary to drive web application functionality. To access files or execute commands anywhere on the file-system, Path Traversal attacks will utilize the ability of special-characters sequences.

The most basic Path Traversal attack uses the "../" special-character sequence to alter the resource location requested in the URL. Although most popular web servers will prevent this technique from escaping the web document root, alternate encodings of the "../" sequence may help bypass the security filters. These method variations include valid and invalid Unicode-encoding ("..%u2216" or "..%c0%af") of the forward slash character, backslash characters ("..\") on Windows-based servers, URL encoded characters "%2e%2e%2f"), and double URL encoding ("..%255c") of the backslash character.

Even if the web server properly restricts Path Traversal attempts in the URL path, a web application itself may still be vulnerable due to improper handling of user-supplied input. This is a common problem of web applications that use template mechanisms or load static text from files. In variations of the attack, the original URL parameter value is substituted with the file name of one of the web application's dynamic scripts. Consequently, the results can reveal source code because the file is interpreted as text instead of an executable script. These techniques often employ additional special characters such as the dot (".") to reveal the listing of the current working directory, or "%00" NULL characters in order to bypass rudimentary file extension checks.

* URL: http://app:8000/prets%3Fstatut=prets
  * Node Name: `http://app:8000/prets (statut)`
  * Method: `GET`
  * Parameter: `statut`
  * Attack: `prets`
  * Evidence: ``
  * Other Info: ``
* URL: http://app:8000/livres/10/exemplaires
  * Node Name: `http://app:8000/livres/10/exemplaires ()(code,csrf_token)`
  * Method: `POST`
  * Parameter: `code`
  * Attack: `/exemplaires`
  * Evidence: ``
  * Other Info: ``
* URL: http://app:8000/livres/10001/exemplaires
  * Node Name: `http://app:8000/livres/10001/exemplaires ()(code,csrf_token)`
  * Method: `POST`
  * Parameter: `code`
  * Attack: `exemplaires`
  * Evidence: ``
  * Other Info: ``
* URL: http://app:8000/livres/10002/exemplaires
  * Node Name: `http://app:8000/livres/10002/exemplaires ()(code,csrf_token)`
  * Method: `POST`
  * Parameter: `code`
  * Attack: `\exemplaires`
  * Evidence: ``
  * Other Info: ``


Instances: 4

### Solution

Assume all input is malicious. Use an "accept known good" input validation strategy, i.e., use an allow list of acceptable inputs that strictly conform to specifications. Reject any input that does not strictly conform to specifications, or transform it into something that does. Do not rely exclusively on looking for malicious or malformed inputs (i.e., do not rely on a deny list). However, deny lists can be useful for detecting potential attacks or determining which inputs are so malformed that they should be rejected outright.

When performing input validation, consider all potentially relevant properties, including length, type of input, the full range of acceptable values, missing or extra inputs, syntax, consistency across related fields, and conformance to business rules. As an example of business rule logic, "boat" may be syntactically valid because it only contains alphanumeric characters, but it is not valid if you are expecting colors such as "red" or "blue."

For filenames, use stringent allow lists that limit the character set to be used. If feasible, only allow a single "." character in the filename to avoid weaknesses, and exclude directory separators such as "/". Use an allow list of allowable file extensions.

Warning: if you attempt to cleanse your data, then do so that the end result is not in the form that can be dangerous. A sanitizing mechanism can remove characters such as '.' and ';' which may be required for some exploits. An attacker can try to fool the sanitizing mechanism into "cleaning" data into a dangerous form. Suppose the attacker injects a '.' inside a filename (e.g. "sensi.tiveFile") and the sanitizing mechanism removes the character resulting in the valid filename, "sensitiveFile". If the input data are now assumed to be safe, then the file may be compromised. 

Inputs should be decoded and canonicalized to the application's current internal representation before being validated. Make sure that your application does not decode the same input twice. Such errors could be used to bypass allow list schemes by introducing dangerous inputs after they have been checked.

Use a built-in path canonicalization function (such as realpath() in C) that produces the canonical version of the pathname, which effectively removes ".." sequences and symbolic links.

Run your code using the lowest privileges that are required to accomplish the necessary tasks. If possible, create isolated accounts with limited privileges that are only used for a single task. That way, a successful attack will not immediately give the attacker access to the rest of the software or its environment. For example, database applications rarely need to run as the database administrator, especially in day-to-day operations.

When the set of acceptable objects, such as filenames or URLs, is limited or known, create a mapping from a set of fixed input values (such as numeric IDs) to the actual filenames or URLs, and reject all other inputs.

Run your code in a "jail" or similar sandbox environment that enforces strict boundaries between the process and the operating system. This may effectively restrict which files can be accessed in a particular directory or which commands can be executed by your software.

OS-level examples include the Unix chroot jail, AppArmor, and SELinux. In general, managed code may provide some protection. For example, java.io.FilePermission in the Java SecurityManager allows you to specify restrictions on file operations.

This may not be a feasible solution, and it only limits the impact to the operating system; the rest of your application may still be subject to compromise.


### Reference


* [ https://owasp.org/www-community/attacks/Path_Traversal ](https://owasp.org/www-community/attacks/Path_Traversal)
* [ https://cwe.mitre.org/data/definitions/22.html ](https://cwe.mitre.org/data/definitions/22.html)


#### CWE Id: [ 22 ](https://cwe.mitre.org/data/definitions/22.html)


#### WASC Id: 33

#### Source ID: 1

### [ Application Error Disclosure ](https://www.zaproxy.org/docs/alerts/90022/)



##### Low (Medium)

### Description

This page contains an error/warning message that may disclose sensitive information like the location of the file that produced the unhandled exception. This information can be used to launch further attacks against the web application. The alert could be a false positive if the error message is found inside a documentation page.

* URL: http://app:8000/prets
  * Node Name: `http://app:8000/prets ()(adherent_id,csrf_token,exemplaire_id)`
  * Method: `POST`
  * Parameter: ``
  * Attack: ``
  * Evidence: `HTTP/1.1 500 Internal Server Error`
  * Other Info: ``


Instances: 1

### Solution

Review the source code of this page. Implement custom error pages. Consider implementing a mechanism to provide a unique error reference/identifier to the client (browser) while logging the details on the server side and not exposing them to the user.

### Reference



#### CWE Id: [ 550 ](https://cwe.mitre.org/data/definitions/550.html)


#### WASC Id: 13

#### Source ID: 3

### [ Timestamp Disclosure - Unix ](https://www.zaproxy.org/docs/alerts/10096/)



##### Low (Low)

### Description

A timestamp was disclosed by the application/web server. - Unix

* URL: http://app:8000/livres/100
  * Node Name: `http://app:8000/livres/100`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `1795724804`
  * Other Info: `1795724804, which evaluates to: 2026-11-26 20:26:44.`
* URL: http://app:8000/livres/100
  * Node Name: `http://app:8000/livres/100`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `1795724834`
  * Other Info: `1795724834, which evaluates to: 2026-11-26 20:27:14.`
* URL: http://app:8000/livres/1003
  * Node Name: `http://app:8000/livres/1003`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `1795724804`
  * Other Info: `1795724804, which evaluates to: 2026-11-26 20:26:44.`
* URL: http://app:8000/livres/nouveau
  * Node Name: `http://app:8000/livres/nouveau`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `1795724804`
  * Other Info: `1795724804, which evaluates to: 2026-11-26 20:26:44.`
* URL: http://app:8000/livres/nouveau
  * Node Name: `http://app:8000/livres/nouveau`
  * Method: `GET`
  * Parameter: ``
  * Attack: ``
  * Evidence: `1795724833`
  * Other Info: `1795724833, which evaluates to: 2026-11-26 20:27:13.`

Instances: Systemic


### Solution

Manually confirm that the timestamp data is not sensitive, and that the data cannot be aggregated to disclose exploitable patterns.

### Reference


* [ https://cwe.mitre.org/data/definitions/200.html ](https://cwe.mitre.org/data/definitions/200.html)


#### CWE Id: [ 497 ](https://cwe.mitre.org/data/definitions/497.html)


#### WASC Id: 13

#### Source ID: 3

### [ Authentication Request Identified ](https://www.zaproxy.org/docs/alerts/10111/)



##### Informational (Low)

### Description

The given request has been identified as an authentication request. The 'Other Info' field contains a set of key=value lines which identify any relevant fields. If the request is in a context which has an Authentication Method set to "Auto-Detect" then this rule will change the authentication to match the request identified.

* URL: http://app:8000/admin/utilisateurs
  * Node Name: `http://app:8000/admin/utilisateurs ()(csrf_token,email,mot_de_passe,nom,role)`
  * Method: `POST`
  * Parameter: `email`
  * Attack: ``
  * Evidence: `mot_de_passe`
  * Other Info: `userParam=email
userValue=zaproxy@example.com
passwordParam=mot_de_passe
referer=http://app:8000/admin/utilisateurs
csrfToken=csrf_token`


Instances: 1

### Solution

This is an informational alert rather than a vulnerability and so there is nothing to fix.

### Reference


* [ https://www.zaproxy.org/docs/desktop/addons/authentication-helper/auth-req-id/ ](https://www.zaproxy.org/docs/desktop/addons/authentication-helper/auth-req-id/)



#### Source ID: 3

### [ Session Management Response Identified ](https://www.zaproxy.org/docs/alerts/10112/)



##### Informational (Medium)

### Description

The given response has been identified as containing a session management token. The 'Other Info' field contains a set of header tokens that can be used in the Header Based Session Management Method. If the request is in a context which has a Session Management Method set to "Auto-Detect" then this rule will change the session management to use the tokens identified.

* URL: http://app:8000
  * Node Name: `http://app:8000`
  * Method: `GET`
  * Parameter: `csrf_token`
  * Attack: ``
  * Evidence: `csrf_token`
  * Other Info: `cookie:csrf_token`
* URL: http://app:8000/
  * Node Name: `http://app:8000/`
  * Method: `GET`
  * Parameter: `csrf_token`
  * Attack: ``
  * Evidence: `csrf_token`
  * Other Info: `cookie:csrf_token`
* URL: http://app:8000/robots.txt
  * Node Name: `http://app:8000/robots.txt`
  * Method: `GET`
  * Parameter: `csrf_token`
  * Attack: ``
  * Evidence: `csrf_token`
  * Other Info: `cookie:csrf_token`
* URL: http://app:8000/sitemap.xml
  * Node Name: `http://app:8000/sitemap.xml`
  * Method: `GET`
  * Parameter: `csrf_token`
  * Attack: ``
  * Evidence: `csrf_token`
  * Other Info: `cookie:csrf_token`


Instances: 4

### Solution

This is an informational alert rather than a vulnerability and so there is nothing to fix.

### Reference


* [ https://www.zaproxy.org/docs/desktop/addons/authentication-helper/session-mgmt-id/ ](https://www.zaproxy.org/docs/desktop/addons/authentication-helper/session-mgmt-id/)



#### Source ID: 3

### [ User Controllable HTML Element Attribute (Potential XSS) ](https://www.zaproxy.org/docs/alerts/10031/)



##### Informational (Low)

### Description

This check looks at user-supplied input in query string parameters and POST data to identify where certain HTML attribute values might be controlled. This provides hot-spot detection for XSS (cross-site scripting) that will require further review by a security analyst to determine exploitability.

* URL: http://app:8000/admin/audit%3Faction=AUTEUR_CREE
  * Node Name: `http://app:8000/admin/audit (action)`
  * Method: `GET`
  * Parameter: `action`
  * Attack: ``
  * Evidence: ``
  * Other Info: `User-controlled HTML attribute values were found. Try injecting special characters to see if XSS might be possible. The page at the following URL:

http://app:8000/admin/audit?action=AUTEUR_CREE

appears to include user input in:
a(n) [option] tag [value] attribute

The user input found was:
action=AUTEUR_CREE

The user-controlled value was:
auteur_cree`
* URL: http://app:8000/prets%3Fstatut=EN_COURS
  * Node Name: `http://app:8000/prets (statut)`
  * Method: `GET`
  * Parameter: `statut`
  * Attack: ``
  * Evidence: ``
  * Other Info: `User-controlled HTML attribute values were found. Try injecting special characters to see if XSS might be possible. The page at the following URL:

http://app:8000/prets?statut=EN_COURS

appears to include user input in:
a(n) [option] tag [value] attribute

The user input found was:
statut=EN_COURS

The user-controlled value was:
en_cours`


Instances: 2

### Solution

Validate all input and sanitize output it before writing to any HTML attributes.

### Reference


* [ https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html ](https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html)


#### CWE Id: [ 20 ](https://cwe.mitre.org/data/definitions/20.html)


#### WASC Id: 20

#### Source ID: 3


