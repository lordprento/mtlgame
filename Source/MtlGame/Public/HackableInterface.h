#pragma once

#include "CoreMinimal.h"
#include "UObject/Interface.h"
#include "HackableInterface.generated.h"

UINTERFACE(MinimalAPI, BlueprintType)
class UHackableInterface : public UInterface
{
	GENERATED_BODY()
};

/**
 * Abstract contract for anything the player can jack into (doors, cameras, vehicles, city systems).
 * Implement on the actor; do not poll hack state from Tick.
 */
class MTLGAME_API IHackableInterface
{
	GENERATED_BODY()

public:
	UFUNCTION(BlueprintNativeEvent, BlueprintCallable, Category="MTL|Hack")
	bool CanBeHacked(APawn* InstigatorPawn) const;

	UFUNCTION(BlueprintNativeEvent, BlueprintCallable, Category="MTL|Hack")
	float GetHackDuration() const;

	UFUNCTION(BlueprintNativeEvent, BlueprintCallable, Category="MTL|Hack")
	void StartHack(APawn* InstigatorPawn);

	UFUNCTION(BlueprintNativeEvent, BlueprintCallable, Category="MTL|Hack")
	void AbortHack(APawn* InstigatorPawn);

	UFUNCTION(BlueprintNativeEvent, BlueprintCallable, Category="MTL|Hack")
	void CompleteHack(APawn* InstigatorPawn);
};
