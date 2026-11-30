defmodule Shop.Orders do
  alias Shop.Repo

  def get!(id), do: Repo.get!(Shop.Order, id)
end
