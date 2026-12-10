(function () {
  "use strict";

  var payload = JSON.parse(document.getElementById("catalog-data").textContent);
  var categories = (payload.categories.objects || []).map(function (category) {
    return Object.assign({}, category, {id: String(category.id)});
  });
  var apps = (payload.applications.objects || []).map(function (app) {
    var categoryPath = String(app.category || "").split("/");
    return Object.assign({}, app, {
      categoryId: categoryPath.length > 4 ? categoryPath[4] : "",
      featured: Boolean(app.featured || app.is_featured),
      sources: Array.isArray(app.sources) ? app.sources : [],
      isInstalled: false
    });
  });

  var featuredId = "@featured";
  var newId = "@new";
  var allId = "@all";
  var activeCategory = featuredId;
  var currentApp = null;
  var action = {label: "Checking…", id: 0, disabled: true};
  var commandSequence = 0;
  var categoryList = document.getElementById("category-list");
  var content = document.getElementById("main-content");
  var search = document.getElementById("app-search");

  function announce(command) {
    commandSequence += 1;
    document.title = Array.prototype.slice.call(arguments).concat(
      commandSequence).join("::");
  }

  function getCategoryName(id) {
    var category = categories.find(function (candidate) {
      return candidate.id === String(id);
    });
    return category ? category.name : "Other";
  }

  function appMatchesSearch(app, query) {
    if (!query) {
      return true;
    }
    var searchable = [
      app.name,
      app.summary,
      app.package
    ].join(" ").toLowerCase();
    return searchable.indexOf(query) !== -1;
  }

  function getAppsForCategory(id) {
    var query = search.value.trim().toLowerCase();
    var matching = apps.filter(function (app) {
      return appMatchesSearch(app, query);
    });

    if (id === featuredId) {
      return matching.filter(function (app) {
        return app.featured;
      });
    }
    if (id === newId) {
      return matching.slice().sort(function (left, right) {
        return Number(right.pub_date || 0) - Number(left.pub_date || 0);
      });
    }
    if (id === allId) {
      return matching;
    }
    return matching.filter(function (app) {
      return app.categoryId === id;
    });
  }

  function makeElement(tagName, className, text) {
    var element = document.createElement(tagName);
    if (className) {
      element.className = className;
    }
    if (text !== undefined) {
      element.textContent = text;
    }
    return element;
  }

  function makeCategoryButton(id, name) {
    var button = makeElement("button", "category-button", name);
    button.type = "button";
    button.classList.toggle("selected", activeCategory === id);
    button.addEventListener("click", function () {
      activeCategory = id;
      currentApp = null;
      render();
    });
    return button;
  }

  function renderCategories() {
    categoryList.textContent = "";
    categoryList.appendChild(makeCategoryButton(featuredId, "Featured"));
    categoryList.appendChild(makeCategoryButton(newId, "New Apps"));
    categoryList.appendChild(makeCategoryButton(allId, "All Apps"));
    categories.forEach(function (category) {
      categoryList.appendChild(
        makeCategoryButton(category.id, category.name));
    });
  }

  function setImageSource(image, app) {
    image.src = app.logo || "../pixmaps/common-logo.png";
    image.alt = "";
    image.addEventListener("error", function () {
      image.src = "../pixmaps/common-logo.png";
    }, {once: true});
  }

  function makeAppCard(app) {
    var button = makeElement("button", "app-card");
    button.type = "button";
    button.dataset.package = app.package;

    var image = document.createElement("img");
    setImageSource(image, app);
    button.appendChild(image);

    var text = document.createElement("span");
    text.appendChild(makeElement("span", "app-card-name", app.name));
    text.appendChild(makeElement(
      "span", "app-card-summary", app.summary || app.package));
    button.appendChild(text);

    button.addEventListener("click", function () {
      window.UbuntuTweakApps.selectAppByPackage(app.package);
    });
    return button;
  }

  function renderAppGrid(items) {
    var grid = makeElement("div", "app-grid");
    items.forEach(function (app) {
      grid.appendChild(makeAppCard(app));
    });
    return grid;
  }

  function renderList() {
    var heading = activeCategory === featuredId ? "Featured" :
      activeCategory === newId ? "New Apps" :
      activeCategory === allId ? "All Apps" : getCategoryName(activeCategory);
    content.textContent = "";
    content.appendChild(makeElement("h2", "", heading));

    if (activeCategory === allId) {
      var renderedAny = false;
      categories.forEach(function (category) {
        var categoryApps = getAppsForCategory(category.id);
        if (categoryApps.length) {
          renderedAny = true;
          content.appendChild(makeElement("h2", "", category.name));
          content.appendChild(renderAppGrid(categoryApps));
        }
      });
      if (!renderedAny) {
        content.appendChild(makeElement(
          "p", "empty-state", "No applications match this search."));
      }
      return;
    }

    var categoryApps = getAppsForCategory(activeCategory);
    if (!categoryApps.length) {
      content.appendChild(makeElement(
        "p", "empty-state", "No applications match this category and search."));
      return;
    }
    content.appendChild(renderAppGrid(categoryApps));
  }

  function renderSources(app) {
    var section = makeElement("section", "source-list");
    section.appendChild(makeElement("h3", "", "Sources"));
    if (!app.sources.length) {
      section.appendChild(makeElement(
        "p", "", "Packages come from your configured software sources."));
      return section;
    }

    var list = document.createElement("ul");
    app.sources.forEach(function (source) {
      var item = document.createElement("li");
      var link = document.createElement("a");
      link.textContent = source.name || source.website || "Software source";
      link.href = source.website || source.url || "#";
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      item.appendChild(link);
      list.appendChild(item);
    });
    section.appendChild(list);
    return section;
  }

  function renderDetails(app) {
    content.textContent = "";
    var back = makeElement("button", "back-button", "Back to apps");
    back.type = "button";
    back.addEventListener("click", function () {
      currentApp = null;
      render();
    });
    content.appendChild(back);

    var detail = makeElement("div", "app-detail");
    var actions = makeElement("div", "detail-actions");
    var image = makeElement("img", "app-detail-icon");
    setImageSource(image, app);
    actions.appendChild(image);

    var button = makeElement("button", "install-button", action.label);
    button.type = "button";
    button.disabled = action.disabled;
    button.dataset.actionId = String(action.id);
    button.addEventListener("click", function () {
      if (!button.disabled) {
        announce("do_action_for_app", app.package, action.id);
      }
    });
    actions.appendChild(button);
    detail.appendChild(actions);

    var text = document.createElement("div");
    text.appendChild(makeElement("h2", "app-detail-name", app.name));
    text.appendChild(makeElement(
      "p", "app-detail-summary", app.summary || ""));
    text.appendChild(makeElement("p", "package-name", "Package: " + app.package));
    text.appendChild(renderSources(app));
    detail.appendChild(text);
    content.appendChild(detail);
  }

  function render() {
    renderCategories();
    if (currentApp) {
      renderDetails(currentApp);
    } else {
      renderList();
    }
  }

  search.addEventListener("input", function () {
    if (!currentApp) {
      render();
    }
  });

  window.UbuntuTweakApps = {
    initialize: function () {
      announce("initialize_apps");
    },
    selectAppByPackage: function (packageName) {
      var app = apps.find(function (candidate) {
        return candidate.package === packageName;
      });
      if (!app) {
        return false;
      }
      currentApp = app;
      action = {label: "Checking…", id: 0, disabled: true};
      render();
      announce("update_app", app.package);
      return true;
    },
    setInstalledMap: function (installed) {
      apps.forEach(function (app) {
        app.isInstalled = Boolean(installed[app.package]);
      });
      render();
    },
    setInstalled: function (packageName, installed) {
      var app = apps.find(function (candidate) {
        return candidate.package === packageName;
      });
      if (app) {
        app.isInstalled = Boolean(installed);
      }
      if (currentApp && currentApp.package === packageName) {
        render();
      }
    },
    setActionButton: function (label, actionId, disabled) {
      action = {
        label: label,
        id: Number(actionId),
        disabled: Boolean(disabled)
      };
      if (currentApp) {
        render();
      }
    },
    resize: function (height) {
      document.querySelector(".app-shell").style.height = height + "px";
    }
  };

  render();
})();
