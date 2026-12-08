import sys, modal
app = modal.App("perfprep-dbg")
with modal.enable_output():
    img = modal.Image.from_dockerfile(sys.argv[1])
    with app.run():
        sb = modal.Sandbox.create("true", app=app, image=img)
        sb.wait()
print("BUILD OK")
