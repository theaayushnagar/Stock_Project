from flask import Flask, render_template, request
from analyzer import Analyze

app = Flask(__name__)

analyzer = Analyze()

@app.route("/", methods=["GET", "POST"])
def home():
    result = None
    if request.method == "POST":
        stock = request.form.get("stock")
        import io, sys

        buffer = io.StringIO()
        sys.stdout = buffer

        analyzer.analyze_stock(stock)

        sys.stdout = sys.__stdout__
        result = buffer.getvalue()

    return render_template("index.html", result=result)

if __name__ == "__main__":
    app.run(debug=True)