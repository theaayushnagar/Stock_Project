import os

from flask import Flask, render_template, request

from analyzer import Analyze

app = Flask(__name__)
analyzer = Analyze()


@app.route("/", methods=["GET", "POST"])
def home():
    result = None
    if request.method == "POST":
        stock = request.form.get("stock", "")
        try:
            result = analyzer.analyze_stock(stock)
        except Exception:
            app.logger.exception("Stock analysis failed")
            result = "The analysis could not be completed. Check the configured data provider and try again."

    return render_template("index.html", result=result)


if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG") == "1")
