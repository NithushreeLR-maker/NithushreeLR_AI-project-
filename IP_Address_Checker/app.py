from flask import Flask, render_template, request
import ipaddress

app = Flask(__name__)

# Example authorized IP addresses
AUTHORIZED_IPS = {
    "127.0.0.1",
    "192.168.1.10",
    "192.168.1.20"
}


@app.route("/", methods=["GET", "POST"])
def home():
    result = None
    status = None
    ip_address = ""

    if request.method == "POST":
        ip_address = request.form.get("ip_address", "").strip()

        try:
            # Check whether IP is valid
            ipaddress.ip_address(ip_address)

            if ip_address in AUTHORIZED_IPS:
                result = "Valid and Authorized IP Address"
                status = "success"
            else:
                result = "Valid but Unauthorized IP Address"
                status = "warning"

        except ValueError:
            result = "Invalid IP Address"
            status = "danger"

    return render_template(
        "index.html",
        result=result,
        status=status,
        ip_address=ip_address
    )


if __name__ == "__main__":
    app.run(debug=True)